"""Authentication API blueprint implementing JWT + RBAC endpoints."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, g
from sqlalchemy.orm import Session

from solmaior_backend.extensions import db
from solmaior_backend.services.auth import AuthService
from solmaior_backend.middleware.auth import AuthMiddleware

def get_db_session():
    """Get database session from Flask-SQLAlchemy extension."""
    return db.session
from solmaior_backend.api.schemas.auth import (
    LoginRequest, LoginResponse, RefreshTokenRequest, RefreshTokenResponse,
    RegisterRequest, PasswordChangeRequest, PasswordResetRequest, PasswordResetConfirm,
    MFASetupRequest, MFASetupResponse, MFAVerifyRequest, LogoutRequest, LogoutResponse
)

# Create blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')

# Initialize middleware
auth_middleware = AuthMiddleware(get_db_session)


@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return JWT tokens."""
    try:
        data = request.get_json()
        login_request = LoginRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        response = auth_service.login(
            login_request,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        return jsonify(response.model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Authentication failed'}), 500
    finally:
        db.close()


@auth_bp.route('/refresh', methods=['POST'])
def refresh_token():
    """Refresh access token using refresh token."""
    try:
        data = request.get_json()
        refresh_request = RefreshTokenRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        response = auth_service.refresh_token(refresh_request)
        
        return jsonify(response.model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Token refresh failed'}), 500
    finally:
        db.close()


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register new user and return JWT tokens."""
    try:
        data = request.get_json()
        register_request = RegisterRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        response = auth_service.register(register_request)
        
        return jsonify(response.model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Registration failed'}), 500
    finally:
        db.close()


@auth_bp.route('/logout', methods=['POST'])
@auth_middleware.require_auth
def logout():
    """Logout user and revoke tokens."""
    try:
        data = request.get_json() or {}
        logout_request = LogoutRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        response = auth_service.logout(g.current_user_id, logout_request)
        
        return jsonify(response.model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Logout failed'}), 500
    finally:
        db.close()


@auth_bp.route('/me', methods=['GET'])
@auth_middleware.require_auth
def get_current_user():
    """Get current authenticated user information."""
    try:
        db = get_db_session()
        
        # Get user with school information
        from solmaior_backend.db.models.core import User, School
        from solmaior_backend.api.schemas.auth import UserResponse, SchoolResponse
        
        user = db.get(User, g.current_user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        school = db.get(School, user.school_id)
        if not school:
            return jsonify({'error': 'School not found'}), 404
        
        return jsonify({
            'user': UserResponse.model_validate(user).model_dump(),
            'school': SchoolResponse.model_validate(school).model_dump(),
            'permissions': g.current_permissions,
            'role': g.current_user_role
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user information'}), 500
    finally:
        db.close()


@auth_bp.route('/change-password', methods=['POST'])
@auth_middleware.require_auth
def change_password():
    """Change current user's password."""
    try:
        data = request.get_json()
        change_request = PasswordChangeRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        success = auth_service.change_password(g.current_user_id, change_request)
        
        if success:
            return jsonify({'message': 'Password changed successfully'}), 200
        else:
            return jsonify({'error': 'Password change failed'}), 400
            
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Password change failed'}), 500
    finally:
        db.close()


@auth_bp.route('/mfa/setup', methods=['POST'])
@auth_middleware.require_auth
def setup_mfa():
    """Setup multi-factor authentication."""
    try:
        data = request.get_json()
        mfa_request = MFASetupRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        response = auth_service.setup_mfa(g.current_user_id, mfa_request)
        
        return jsonify(response.model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'MFA setup failed'}), 500
    finally:
        db.close()


@auth_bp.route('/mfa/verify', methods=['POST'])
@auth_middleware.require_auth
def verify_mfa():
    """Verify MFA code and enable MFA."""
    try:
        data = request.get_json()
        mfa_request = MFAVerifyRequest(**data)
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        success = auth_service.verify_mfa(g.current_user_id, mfa_request)
        
        if success:
            return jsonify({'message': 'MFA enabled successfully'}), 200
        else:
            return jsonify({'error': 'MFA verification failed'}), 400
            
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'MFA verification failed'}), 500
    finally:
        db.close()


@auth_bp.route('/mfa/disable', methods=['POST'])
@auth_middleware.require_auth
def disable_mfa():
    """Disable multi-factor authentication."""
    try:
        data = request.get_json()
        password = data.get('password')
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        
        db = get_db_session()
        auth_service = AuthService(db)
        
        # Verify password first
        from solmaior_backend.db.models.core import User
        user = db.get(User, g.current_user_id)
        if not user or not auth_service._verify_password(password, user.password_hash):
            return jsonify({'error': 'Invalid password'}), 400
        
        # Disable MFA
        user.mfa_enabled = False
        user.mfa_secret = None
        
        db.commit()
        
        return jsonify({'message': 'MFA disabled successfully'}), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'MFA disable failed'}), 500
    finally:
        db.close()


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Request password reset."""
    try:
        data = request.get_json()
        reset_request = PasswordResetRequest(**data)
        
        # TODO: Implement password reset email sending
        # For now, just return success message
        return jsonify({
            'message': 'If the email exists, a password reset link will be sent'
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Password reset request failed'}), 500


@auth_bp.route('/reset-password/confirm', methods=['POST'])
def reset_password_confirm():
    """Confirm password reset with token."""
    try:
        data = request.get_json()
        confirm_request = PasswordResetConfirm(**data)
        
        # TODO: Implement password reset confirmation
        # For now, just return success message
        return jsonify({'message': 'Password reset successfully'}), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Password reset confirmation failed'}), 500


@auth_bp.route('/sessions', methods=['GET'])
@auth_middleware.require_auth
def list_sessions():
    """List active sessions for current user."""
    try:
        db = get_db_session()
        
        from solmaior_backend.db.models.core import RefreshToken
        
        # Get active refresh tokens for user
        tokens = db.execute(
            "SELECT id, device_info, ip_address, created_at, expires_at "
            "FROM refresh_tokens "
            "WHERE user_id = :user_id AND is_revoked = FALSE AND expires_at > NOW() "
            "ORDER BY created_at DESC"
        ).fetchall()
        
        sessions = []
        for token in tokens:
            sessions.append({
                'id': str(token[0]),
                'device_info': token[1],
                'ip_address': token[2],
                'created_at': token[3].isoformat() if token[3] else None,
                'expires_at': token[4].isoformat() if token[4] else None,
                'is_current': False  # TODO: Determine if this is the current session
            })
        
        return jsonify({'sessions': sessions}), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to list sessions'}), 500
    finally:
        db.close()


@auth_bp.route('/sessions/<session_id>', methods=['DELETE'])
@auth_middleware.require_auth
def revoke_session(session_id: str):
    """Revoke a specific session."""
    try:
        import uuid
        session_uuid = uuid.UUID(session_id)
        
        db = get_db_session()
        
        from solmaior_backend.db.models.core import RefreshToken
        
        # Revoke the specific refresh token
        token = db.execute(
            "SELECT * FROM refresh_tokens "
            "WHERE id = :session_id AND user_id = :user_id AND is_revoked = FALSE"
        ).fetchone()
        
        if not token:
            return jsonify({'error': 'Session not found'}), 404
        
        # Update token as revoked
        db.execute(
            "UPDATE refresh_tokens "
            "SET is_revoked = TRUE, revoked_at = NOW() "
            "WHERE id = :session_id",
            {'session_id': session_uuid}
        )
        
        db.commit()
        
        return jsonify({'message': 'Session revoked successfully'}), 200
        
    except ValueError:
        return jsonify({'error': 'Invalid session ID'}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to revoke session'}), 500
    finally:
        db.close()


# Error handlers
@auth_bp.errorhandler(400)
def bad_request(error):
    """Handle bad request errors."""
    return jsonify({'error': 'Bad request'}), 400


@auth_bp.errorhandler(401)
def unauthorized(error):
    """Handle unauthorized errors."""
    return jsonify({'error': 'Unauthorized'}), 401


@auth_bp.errorhandler(403)
def forbidden(error):
    """Handle forbidden errors."""
    return jsonify({'error': 'Forbidden'}), 403


@auth_bp.errorhandler(404)
def not_found(error):
    """Handle not found errors."""
    return jsonify({'error': 'Not found'}), 404


@auth_bp.errorhandler(500)
def internal_error(error):
    """Handle internal server errors."""
    return jsonify({'error': 'Internal server error'}), 500
