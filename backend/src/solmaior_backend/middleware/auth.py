"""Authentication middleware for JWT token validation and RBAC."""

from __future__ import annotations

import uuid
from typing import Optional, Callable, List, TYPE_CHECKING
from functools import wraps

from flask import request, jsonify, g
from sqlalchemy.orm import Session

from solmaior_backend.core import context
from solmaior_backend.config.settings import get_settings
from solmaior_backend.db.models.core import User, School

if TYPE_CHECKING:  # pragma: no cover - import for type checking only
    from solmaior_backend.services.auth import AuthService


def _get_auth_service(db: Session) -> "AuthService":
    from solmaior_backend.services.auth import AuthService  # Local import avoids circular dependency

    return AuthService(db)


class AuthMiddleware:
    """Middleware for handling JWT authentication and RBAC."""

    def __init__(self, db_session_factory: Callable[[], Session]):
        self.db_session_factory = db_session_factory
        self.settings = get_settings()

    def extract_token_from_header(self) -> Optional[str]:
        """Extract JWT token from Authorization header."""
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None
        
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return None
        
        return parts[1]

    def require_auth(self, f: Callable) -> Callable:
        """Decorator to require JWT authentication."""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token = self.extract_token_from_header()
            if not token:
                return jsonify({'error': 'Missing authorization header'}), 401
            
            try:
                db = self.db_session_factory()
                auth_service = _get_auth_service(db)
                session = auth_service.get_current_session(token)
                
                # Store session in Flask's g object
                g.current_session = session
                g.current_user_id = session.user_id
                g.current_school_id = session.school_id
                g.current_user_role = session.user_role
                g.current_permissions = session.permissions
                
                context.set_user_id(str(session.user_id) if session.user_id else None)
                try:
                    return f(*args, **kwargs)
                finally:
                    context.set_user_id(None)
            except ValueError as e:
                return jsonify({'error': str(e)}), 401
            except Exception as e:
                return jsonify({'error': 'Authentication failed'}), 401
            finally:
                db.close()
        
        return decorated_function

    def require_permissions(self, required_permissions: List[str]) -> Callable:
        """Decorator to require specific permissions."""
        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not hasattr(g, 'current_permissions'):
                    return jsonify({'error': 'Authentication required'}), 401
                
                user_permissions = g.current_permissions
                
                # Check if user has all required permissions
                missing_permissions = []
                for permission in required_permissions:
                    if permission not in user_permissions and '*' not in user_permissions:
                        missing_permissions.append(permission)
                
                if missing_permissions:
                    return jsonify({
                        'error': 'Insufficient permissions',
                        'required': required_permissions,
                        'missing': missing_permissions
                    }), 403
                
                return f(*args, **kwargs)
            
            return decorated_function
        return decorator

    def require_role(self, required_roles: List[str]) -> Callable:
        """Decorator to require specific user roles."""
        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not hasattr(g, 'current_user_role'):
                    return jsonify({'error': 'Authentication required'}), 401
                
                user_role = g.current_user_role
                
                if user_role not in required_roles:
                    return jsonify({
                        'error': 'Insufficient role privileges',
                        'required_roles': required_roles,
                        'current_role': user_role
                    }), 403
                
                return f(*args, **kwargs)
            
            return decorated_function
        return decorator

    def require_same_school(self, school_id_param: str = 'school_id') -> Callable:
        """Decorator to ensure user can only access their own school data."""
        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not hasattr(g, 'current_school_id'):
                    return jsonify({'error': 'Authentication required'}), 401
                
                # Get school_id from request parameters
                target_school_id = None
                
                # Check URL parameters
                if school_id_param in request.view_args:
                    target_school_id = request.view_args[school_id_param]
                # Check query parameters
                elif school_id_param in request.args:
                    target_school_id = request.args[school_id_param]
                # Check JSON body
                elif request.is_json and school_id_param in request.get_json():
                    target_school_id = request.get_json()[school_id_param]
                
                if target_school_id:
                    try:
                        target_school_uuid = uuid.UUID(target_school_id)
                        if target_school_uuid != g.current_school_id:
                            return jsonify({'error': 'Access denied: cross-school access not allowed'}), 403
                    except (ValueError, TypeError):
                        return jsonify({'error': 'Invalid school ID format'}), 400
                
                return f(*args, **kwargs)
            
            return decorated_function
        return decorator

    def require_ownership_or_permission(self, 
                                       user_id_param: str = 'user_id',
                                       permission: str = None) -> Callable:
        """Decorator to allow access if user owns the resource OR has specific permission."""
        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not hasattr(g, 'current_user_id'):
                    return jsonify({'error': 'Authentication required'}), 401
                
                # Get target user_id from request
                target_user_id = None
                
                if user_id_param in request.view_args:
                    target_user_id = request.view_args[user_id_param]
                elif user_id_param in request.args:
                    target_user_id = request.args[user_id_param]
                elif request.is_json and user_id_param in request.get_json():
                    target_user_id = request.get_json()[user_id_param]
                
                if target_user_id:
                    try:
                        target_user_uuid = uuid.UUID(target_user_id)
                        
                        # Allow if user owns the resource
                        if target_user_uuid == g.current_user_id:
                            return f(*args, **kwargs)
                        
                        # Allow if user has specific permission
                        if permission and permission in g.current_permissions:
                            return f(*args, **kwargs)
                        
                        # Allow if user has admin permissions
                        if '*' in g.current_permissions or 'admin' in g.current_user_role:
                            return f(*args, **kwargs)
                        
                        return jsonify({'error': 'Access denied: insufficient permissions'}), 403
                        
                    except (ValueError, TypeError):
                        return jsonify({'error': 'Invalid user ID format'}), 400
                
                return f(*args, **kwargs)
            
            return decorated_function
        return decorator

    def optional_auth(self, f: Callable) -> Callable:
        """Decorator for optional authentication - sets g variables if token present."""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token = self.extract_token_from_header()
            
            if token:
                try:
                    db = self.db_session_factory()
                    auth_service = _get_auth_service(db)
                    session = auth_service.get_current_session(token)
                    
                    # Store session in Flask's g object
                    g.current_session = session
                    g.current_user_id = session.user_id
                    g.current_school_id = session.school_id
                    g.current_user_role = session.user_role
                    g.current_permissions = session.permissions
                    context.set_user_id(str(session.user_id) if session.user_id else None)
                except Exception:
                    # Ignore authentication errors for optional auth
                    pass
                finally:
                    db.close()

            try:
                return f(*args, **kwargs)
            finally:
                if token:
                    context.set_user_id(None)
        
        return decorated_function


# Permission constants based on SPEC
PERMISSIONS = {
    # Admin permissions
    'admin': ['*'],
    
    # Secretary permissions
    'secretary': [
        'students.create', 'students.read', 'students.update', 'students.delete',
        'guardians.create', 'guardians.read', 'guardians.update', 'guardians.delete',
        'contracts.create', 'contracts.view', 'contracts.update',
        'renewals.send', 'renewals.process',
        'payments.view', 'receipts.generate',
        'rooms.manage', 'calendar.manage',
        'lessons.read', 'lessons.create', 'lessons.update', 'lessons.delete',
        'attendance.mark', 'attendance.read'
    ],
    
    # Teacher permissions
    'teacher': [
        'students.read_assigned',
        'lessons.read_own', 'lessons.update_own',
        'attendance.mark_own',
        'feedback.create', 'feedback.read',
        'homework.create', 'homework.grade',
        'materials.upload', 'materials.read',
        'availability.manage_own',
        'tickets.create',
        'reschedules.request'
    ],
    
    # Student permissions
    'student': [
        'profile.read_own', 'profile.update_own',
        'lessons.read_own',
        'attendance.read_own',
        'feedback.read_own',
        'homework.view_own', 'homework.submit',
        'materials.read_enrolled', 'materials.purchase',
        'tickets.create_own',
        'renewals.confirm_own',
        'recitals.register'
    ],
    
    # Guardian permissions
    'guardian': [
        'student.read_child',
        'lessons.read_child',
        'attendance.read_child',
        'feedback.read_child',
        'homework.read_child',
        'payments.view_child', 'payments.pay',
        'contracts.sign',
        'renewals.confirm',
        'tickets.create_for_child'
    ]
}


def get_required_permissions(role: str) -> List[str]:
    """Get required permissions for a role."""
    return PERMISSIONS.get(role, [])
