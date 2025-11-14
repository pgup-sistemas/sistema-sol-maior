"""Authentication schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class LoginRequest(BaseModel):
    """Request schema for user login."""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, description="User password")
    tenant_code: Optional[str] = Field(None, description="School tenant code")
    remember_me: bool = Field(default=False, description="Extend session duration")

    model_config = ConfigDict(extra="forbid")


class LoginResponse(BaseModel):
    """Response schema for successful login."""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiry in seconds")
    user: UserResponse = Field(..., description="Authenticated user data")
    school: SchoolResponse = Field(..., description="School information")
    permissions: list[str] = Field(..., description="User permissions list")

    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    """Request schema for token refresh."""
    refresh_token: str = Field(..., description="Valid refresh token")

    model_config = ConfigDict(extra="forbid")


class RefreshTokenResponse(BaseModel):
    """Response schema for token refresh."""
    access_token: str = Field(..., description="New JWT access token")
    refresh_token: str = Field(..., description="New JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiry in seconds")

    model_config = ConfigDict(from_attributes=True)


class RegisterRequest(BaseModel):
    """Request schema for user registration."""
    name: str = Field(..., min_length=2, max_length=200, description="Full name")
    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=8, description="Password")
    confirm_password: str = Field(..., description="Password confirmation")
    phone: Optional[str] = Field(None, description="Phone number")
    tenant_code: str = Field(..., description="School tenant code")

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

    @model_validator(mode="after")
    def validate_password_strength(self) -> "RegisterRequest":
        password = self.password
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in password):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in password):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in password):
            raise ValueError("Password must contain at least one digit")
        return self


class PasswordChangeRequest(BaseModel):
    """Request schema for password change."""
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_password: str = Field(..., description="New password confirmation")

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "PasswordChangeRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

    @model_validator(mode="after")
    def validate_password_strength(self) -> "PasswordChangeRequest":
        password = self.new_password
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in password):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in password):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in password):
            raise ValueError("Password must contain at least one digit")
        return self


class PasswordResetRequest(BaseModel):
    """Request schema for password reset."""
    email: EmailStr = Field(..., description="User email address")
    tenant_code: Optional[str] = Field(None, description="School tenant code")

    model_config = ConfigDict(extra="forbid")


class PasswordResetConfirm(BaseModel):
    """Request schema for password reset confirmation."""
    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_password: str = Field(..., description="New password confirmation")

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "PasswordResetConfirm":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class MFASetupRequest(BaseModel):
    """Request schema for MFA setup."""
    password: str = Field(..., description="User password for verification")

    model_config = ConfigDict(extra="forbid")


class MFASetupResponse(BaseModel):
    """Response schema for MFA setup."""
    secret: str = Field(..., description="TOTP secret")
    qr_code_url: str = Field(..., description="QR code URL for authenticator apps")
    backup_codes: list[str] = Field(..., description="Backup codes for recovery")

    model_config = ConfigDict(from_attributes=True)


class MFAVerifyRequest(BaseModel):
    """Request schema for MFA verification."""
    code: str = Field(..., min_length=6, max_length=6, description="6-digit TOTP code")
    backup_code: Optional[str] = Field(None, description="Backup recovery code")

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_code_or_backup(self) -> "MFAVerifyRequest":
        if not self.code and not self.backup_code:
            raise ValueError("Either TOTP code or backup code must be provided")
        if self.code and self.backup_code:
            raise ValueError("Provide either TOTP code or backup code, not both")
        return self


class UserResponse(BaseModel):
    """User response schema."""
    id: uuid.UUID = Field(..., description="User ID")
    name: str = Field(..., description="Full name")
    email: str = Field(..., description="Email address")
    role: str = Field(..., description="User role")
    phone: Optional[str] = Field(None, description="Phone number")
    avatar_url: Optional[str] = Field(None, description="Avatar URL")
    is_active: bool = Field(..., description="Account active status")
    email_verified: bool = Field(..., description="Email verification status")
    mfa_enabled: bool = Field(..., description="MFA enabled status")
    last_login_at: Optional[datetime] = Field(None, description="Last login timestamp")
    must_change_password: bool = Field(..., description="Force password change")
    created_at: datetime = Field(..., description="Account creation timestamp")

    model_config = ConfigDict(from_attributes=True)


class SchoolResponse(BaseModel):
    """School response schema."""
    id: uuid.UUID = Field(..., description="School ID")
    name: str = Field(..., description="School name")
    tenant_code: str = Field(..., description="Tenant code")
    slug: Optional[str] = Field(None, description="URL slug")
    logo_url: Optional[str] = Field(None, description="Logo URL")
    website: Optional[str] = Field(None, description="Website URL")
    timezone: str = Field(..., description="School timezone")
    currency: str = Field(..., description="Currency code")
    locale: str = Field(..., description="Locale code")

    model_config = ConfigDict(from_attributes=True)


class SessionInfo(BaseModel):
    """Current session information."""
    user_id: uuid.UUID = Field(..., description="Authenticated user ID")
    school_id: uuid.UUID = Field(..., description="Current school ID")
    user_role: str = Field(..., description="User role")
    permissions: list[str] = Field(..., description="User permissions")
    session_id: Optional[str] = Field(None, description="Session identifier")
    device_info: Optional[str] = Field(None, description="Device information")
    ip_address: Optional[str] = Field(None, description="IP address")
    created_at: datetime = Field(..., description="Session creation time")

    model_config = ConfigDict(from_attributes=True)


class LogoutRequest(BaseModel):
    """Request schema for logout."""
    refresh_token: Optional[str] = Field(None, description="Refresh token to revoke")
    logout_all_devices: bool = Field(default=False, description="Logout from all devices")

    model_config = ConfigDict(extra="forbid")


class LogoutResponse(BaseModel):
    """Response schema for logout."""
    message: str = Field(..., description="Logout confirmation message")
    revoked_sessions: int = Field(..., description="Number of revoked sessions")

    model_config = ConfigDict(from_attributes=True)
