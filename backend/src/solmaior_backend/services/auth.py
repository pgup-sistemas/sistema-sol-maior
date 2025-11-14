"""Authentication service implementing JWT + RBAC following SolMaior SPEC."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import pyotp
import qrcode
from io import BytesIO
import base64

from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from solmaior_backend.config.settings import get_settings
from solmaior_backend.db.models.core import User, School, RefreshToken, PasswordHistory, Role
from solmaior_backend.api.schemas.auth import (
    LoginRequest, LoginResponse, RefreshTokenRequest, RefreshTokenResponse,
    RegisterRequest, PasswordChangeRequest, PasswordResetRequest, PasswordResetConfirm,
    MFASetupRequest, MFASetupResponse, MFAVerifyRequest, UserResponse, SchoolResponse,
    SessionInfo, LogoutRequest, LogoutResponse
)

settings = get_settings()


class AuthService:
    """Service for authentication and authorization operations."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def _hash_password(self, password: str) -> str:
        """Hash password using bcrypt."""
        import bcrypt
        salt = bcrypt.gensalt(rounds=self.settings.bcrypt_rounds)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def _verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash."""
        import bcrypt
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

    def _hash_token(self, token: str) -> str:
        """Hash token for secure storage."""
        return hashlib.sha256(token.encode()).hexdigest()

    def _generate_tokens(self, user: User, school: School) -> tuple[str, str]:
        """Generate JWT access and refresh tokens."""
        import jwt
        
        # Access token payload
        access_payload = {
            'sub': str(user.id),
            'school_id': str(school.id),
            'user_role': user.role,
            'email': user.email,
            'name': user.name,
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(minutes=self.settings.access_token_expiry_minutes),
            'type': 'access'
        }
        
        # Refresh token payload
        refresh_payload = {
            'sub': str(user.id),
            'school_id': str(school.id),
            'jti': str(uuid.uuid4()),  # Unique identifier for refresh token
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(minutes=self.settings.refresh_token_expiry_minutes),
            'type': 'refresh'
        }
        
        access_token = jwt.encode(
            access_payload,
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm
        )
        
        refresh_token = jwt.encode(
            refresh_payload,
            self.settings.jwt_refresh_secret_key,
            algorithm=self.settings.jwt_algorithm
        )
        
        return access_token, refresh_token

    def _verify_jwt_token(self, token: str, secret_key: str) -> Dict[str, Any]:
        """Verify and decode JWT token."""
        import jwt
        try:
            payload = jwt.decode(
                token,
                secret_key,
                algorithms=[self.settings.jwt_algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token")

    def _get_user_permissions(self, user_role: str) -> list[str]:
        """Get permissions list for user role."""
        role = self.db.execute(
            select(Role).where(Role.name == user_role)
        ).scalar_one_or_none()
        
        if not role:
            # Fallback to basic permissions if role not found
            return []
        
        return role.permissions

    def _get_school_by_tenant_code(self, tenant_code: str) -> Optional[School]:
        """Get school by tenant code."""
        return self.db.execute(
            select(School).where(
                and_(
                    School.tenant_code == tenant_code,
                    School.is_active == True
                )
            )
        ).scalar_one_or_none()

    def login(self, request: LoginRequest, ip_address: Optional[str] = None,
              user_agent: Optional[str] = None) -> LoginResponse:
        """Authenticate user and return tokens."""
        # Find user by email
        user = self.db.execute(
            select(User).where(User.email == request.email)
        ).scalar_one_or_none()
        
        if not user:
            raise ValueError("Invalid credentials")
        
        # Check if user is active
        if not user.is_active:
            raise ValueError("Account is disabled")
        
        # Check if account is locked
        if user.locked_until and user.locked_until > datetime.utcnow():
            raise ValueError("Account is temporarily locked")
        
        # Verify password
        if not self._verify_password(request.password, user.password_hash):
            # Increment failed attempts
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=30)
            self.db.commit()
            raise ValueError("Invalid credentials")
        
        # Reset failed attempts on successful login
        user.failed_login_attempts = 0
        user.last_login_at = datetime.utcnow()
        user.last_login_ip = ip_address
        
        # Get school
        school = self.db.get(School, user.school_id)
        if not school or not school.is_active:
            raise ValueError("School is not active")
        
        # Verify tenant code if provided
        if request.tenant_code and school.tenant_code != request.tenant_code:
            raise ValueError("Invalid tenant code")
        
        # Generate tokens
        access_token, refresh_token = self._generate_tokens(user, school)
        
        # Store refresh token
        refresh_token_record = RefreshToken(
            user_id=user.id,
            token_hash=self._hash_token(refresh_token),
            expires_at=datetime.utcnow() + timedelta(minutes=self.settings.refresh_token_expiry_minutes),
            device_info=user_agent,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(refresh_token_record)
        
        self.db.commit()
        
        # Get user permissions
        permissions = self._get_user_permissions(user.role)
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=self.settings.access_token_expiry_minutes * 60,
            user=UserResponse.model_validate(user),
            school=SchoolResponse.model_validate(school),
            permissions=permissions
        )

    def refresh_token(self, request: RefreshTokenRequest) -> RefreshTokenResponse:
        """Refresh access token using refresh token."""
        # Verify refresh token
        payload = self._verify_jwt_token(request.refresh_token, self.settings.jwt_refresh_secret_key)
        
        if payload.get('type') != 'refresh':
            raise ValueError("Invalid token type")
        
        # Find refresh token record
        token_hash = self._hash_token(request.refresh_token)
        refresh_record = self.db.execute(
            select(RefreshToken).where(
                and_(
                    RefreshToken.token_hash == token_hash,
                    RefreshToken.is_revoked == False,
                    RefreshToken.expires_at > datetime.utcnow()
                )
            )
        ).scalar_one_or_none()
        
        if not refresh_record:
            raise ValueError("Invalid or expired refresh token")
        
        # Get user and school
        user = self.db.get(User, refresh_record.user_id)
        if not user or not user.is_active:
            raise ValueError("User not found or inactive")
        
        school = self.db.get(School, user.school_id)
        if not school or not school.is_active:
            raise ValueError("School not found or inactive")
        
        # Revoke old refresh token
        refresh_record.is_revoked = True
        refresh_record.revoked_at = datetime.utcnow()
        
        # Generate new tokens
        access_token, new_refresh_token = self._generate_tokens(user, school)
        
        # Store new refresh token
        new_refresh_record = RefreshToken(
            user_id=user.id,
            token_hash=self._hash_token(new_refresh_token),
            expires_at=datetime.utcnow() + timedelta(minutes=self.settings.refresh_token_expiry_minutes),
            device_info=refresh_record.device_info,
            ip_address=refresh_record.ip_address,
            user_agent=refresh_record.user_agent
        )
        self.db.add(new_refresh_record)
        
        self.db.commit()
        
        return RefreshTokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=self.settings.access_token_expiry_minutes * 60
        )

    def register(self, request: RegisterRequest) -> LoginResponse:
        """Register new user and return tokens."""
        # Find school by tenant code
        school = self._get_school_by_tenant_code(request.tenant_code)
        if not school:
            raise ValueError("Invalid tenant code")
        
        # Check if email already exists
        existing_user = self.db.execute(
            select(User).where(User.email == request.email)
        ).scalar_one_or_none()
        
        if existing_user:
            raise ValueError("Email already registered")
        
        # Create new user
        user = User(
            school_id=school.id,
            name=request.name,
            email=request.email,
            password_hash=self._hash_password(request.password),
            role="student",  # Default role for registration
            phone=request.phone,
            is_active=True,
            email_verified=False
        )
        
        self.db.add(user)
        self.db.flush()  # Get user ID
        
        # Store password in history
        password_history = PasswordHistory(
            user_id=user.id,
            password_hash=user.password_hash
        )
        self.db.add(password_history)
        
        self.db.commit()
        
        # Generate tokens
        access_token, refresh_token = self._generate_tokens(user, school)
        
        # Store refresh token
        refresh_token_record = RefreshToken(
            user_id=user.id,
            token_hash=self._hash_token(refresh_token),
            expires_at=datetime.utcnow() + timedelta(minutes=self.settings.refresh_token_expiry_minutes)
        )
        self.db.add(refresh_token_record)
        
        self.db.commit()
        
        # Get user permissions
        permissions = self._get_user_permissions(user.role)
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=self.settings.access_token_expiry_minutes * 60,
            user=UserResponse.model_validate(user),
            school=SchoolResponse.model_validate(school),
            permissions=permissions
        )

    def logout(self, user_id: uuid.UUID, request: LogoutRequest) -> LogoutResponse:
        """Logout user and revoke tokens."""
        revoked_count = 0
        
        if request.logout_all_devices:
            # Revoke all refresh tokens for user
            refresh_tokens = self.db.execute(
                select(RefreshToken).where(
                    and_(
                        RefreshToken.user_id == user_id,
                        RefreshToken.is_revoked == False
                    )
                )
            ).scalars().all()
            
            for token in refresh_tokens:
                token.is_revoked = True
                token.revoked_at = datetime.utcnow()
                revoked_count += 1
        elif request.refresh_token:
            # Revoke specific refresh token
            token_hash = self._hash_token(request.refresh_token)
            refresh_token = self.db.execute(
                select(RefreshToken).where(
                    and_(
                        RefreshToken.token_hash == token_hash,
                        RefreshToken.user_id == user_id,
                        RefreshToken.is_revoked == False
                    )
                )
            ).scalar_one_or_none()
            
            if refresh_token:
                refresh_token.is_revoked = True
                refresh_token.revoked_at = datetime.utcnow()
                revoked_count = 1
        
        self.db.commit()
        
        return LogoutResponse(
            message="Successfully logged out",
            revoked_sessions=revoked_count
        )

    def setup_mfa(self, user_id: uuid.UUID, request: MFASetupRequest) -> MFASetupResponse:
        """Setup MFA for user."""
        user = self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")
        
        # Verify password
        if not self._verify_password(request.password, user.password_hash):
            raise ValueError("Invalid password")
        
        # Generate TOTP secret
        secret = pyotp.random_base32()
        
        # Generate QR code
        totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user.email,
            issuer_name=f"SolMaior - {user.school_id}"
        )
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        qr_code_url = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"
        
        # Generate backup codes
        backup_codes = [secrets.token_hex(4).upper() for _ in range(10)]
        
        # Store MFA secret temporarily (not enabled yet)
        user.mfa_secret = secret
        
        self.db.commit()
        
        return MFASetupResponse(
            secret=secret,
            qr_code_url=qr_code_url,
            backup_codes=backup_codes
        )

    def verify_mfa(self, user_id: uuid.UUID, request: MFAVerifyRequest) -> bool:
        """Verify MFA code and enable MFA."""
        user = self.db.get(User, user_id)
        if not user or not user.mfa_secret:
            raise ValueError("MFA not set up")
        
        if request.code:
            # Verify TOTP code
            totp = pyotp.TOTP(user.mfa_secret)
            if not totp.verify(request.code, valid_window=1):
                raise ValueError("Invalid verification code")
        elif request.backup_code:
            # TODO: Implement backup code verification
            raise ValueError("Backup codes not implemented yet")
        
        # Enable MFA
        user.mfa_enabled = True
        
        self.db.commit()
        
        return True

    def change_password(self, user_id: uuid.UUID, request: PasswordChangeRequest) -> bool:
        """Change user password."""
        user = self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")
        
        # Verify current password
        if not self._verify_password(request.current_password, user.password_hash):
            raise ValueError("Current password is incorrect")
        
        # Check new password is different
        if self._verify_password(request.new_password, user.password_hash):
            raise ValueError("New password must be different from current password")
        
        # Check password history (prevent reuse of last 5 passwords)
        password_history = self.db.execute(
            select(PasswordHistory)
            .where(PasswordHistory.user_id == user_id)
            .order_by(PasswordHistory.created_at.desc())
            .limit(5)
        ).scalars().all()
        
        for history_item in password_history:
            if self._verify_password(request.new_password, history_item.password_hash):
                raise ValueError("Cannot reuse recent passwords")
        
        # Update password
        user.password_hash = self._hash_password(request.new_password)
        user.password_changed_at = datetime.utcnow()
        user.must_change_password = False
        
        # Add to password history
        new_history = PasswordHistory(
            user_id=user_id,
            password_hash=user.password_hash
        )
        self.db.add(new_history)
        
        # Revoke all refresh tokens (force re-login)
        refresh_tokens = self.db.execute(
            select(RefreshToken).where(
                and_(
                    RefreshToken.user_id == user_id,
                    RefreshToken.is_revoked == False
                )
            )
        ).scalars().all()
        
        for token in refresh_tokens:
            token.is_revoked = True
            token.revoked_at = datetime.utcnow()
        
        self.db.commit()
        
        return True

    def get_current_session(self, access_token: str) -> SessionInfo:
        """Get current session information from access token."""
        payload = self._verify_jwt_token(access_token, self.settings.jwt_secret_key)
        
        if payload.get('type') != 'access':
            raise ValueError("Invalid token type")
        
        user_id = uuid.UUID(payload['sub'])
        school_id = uuid.UUID(payload['school_id'])
        user_role = payload['user_role']
        
        # Get user permissions
        permissions = self._get_user_permissions(user_role)
        
        return SessionInfo(
            user_id=user_id,
            school_id=school_id,
            user_role=user_role,
            permissions=permissions,
            session_id=payload.get('jti'),
            created_at=datetime.fromtimestamp(payload['iat'])
        )
