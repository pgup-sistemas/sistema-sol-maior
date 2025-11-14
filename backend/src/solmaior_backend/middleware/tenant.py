"""Multi-tenancy middleware for tenant isolation following SolMaior SPEC."""

from __future__ import annotations

import uuid
from typing import Optional, Callable, List
from functools import wraps

from flask import request, jsonify, g, current_app
from sqlalchemy.orm import Session, aliased
from sqlalchemy import event
from sqlalchemy.sql import visitors

from solmaior_backend.config.settings import get_settings
from solmaior_backend.db.models.core import School


class TenantMiddleware:
    """Middleware for handling multi-tenant isolation."""

    def __init__(self, db_session_factory: Callable[[], Session]):
        self.db_session_factory = db_session_factory
        self.settings = get_settings()

    def extract_tenant_from_request(self) -> Optional[uuid.UUID]:
        """Extract tenant school_id from request."""
        # Priority 1: From authenticated session (JWT token)
        if hasattr(g, 'current_school_id'):
            return g.current_school_id
        
        # Priority 2: From X-School-Id header
        school_id_header = request.headers.get(self.settings.tenant_header_school_id)
        if school_id_header:
            try:
                return uuid.UUID(school_id_header)
            except ValueError:
                return None
        
        # Priority 3: From X-Tenant-Code header (lookup school_id)
        tenant_code = request.headers.get(self.settings.tenant_header_code)
        if tenant_code:
            db = self.db_session_factory()
            try:
                school = db.execute(
                    "SELECT id FROM schools WHERE tenant_code = :code AND is_active = TRUE",
                    {"code": tenant_code}
                ).scalar_one_or_none()
                return school if school else None
            finally:
                db.close()
        
        return None

    def is_tenant_optional_path(self) -> bool:
        """Check if current path allows optional tenant context."""
        path = request.path
        optional_paths = self.settings.tenant_optional_paths_list
        
        for optional_path in optional_paths:
            if path.startswith(optional_path):
                return True
        
        return False

    def require_tenant(self, f: Callable) -> Callable:
        """Decorator to require tenant context."""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Skip tenant check for optional paths
            if self.is_tenant_optional_path():
                return f(*args, **kwargs)
            
            tenant_id = self.extract_tenant_from_request()
            if not tenant_id:
                return jsonify({
                    'error': 'Tenant context required',
                    'message': f'Missing {self.settings.tenant_header_school_id} or {self.settings.tenant_header_code} header'
                }), 400
            
            # Validate tenant exists and is active
            db = self.db_session_factory()
            try:
                school = db.execute(
                    "SELECT id, is_active FROM schools WHERE id = :tenant_id",
                    {"tenant_id": tenant_id}
                ).scalar_one_or_none()
                
                if not school:
                    return jsonify({'error': 'Tenant not found'}), 404
                
                if not school.is_active:
                    return jsonify({'error': 'Tenant is inactive'}), 403
                
                # Store tenant in Flask's g object
                g.current_tenant_id = tenant_id
                
                return f(*args, **kwargs)
            finally:
                db.close()
        
        return decorated_function

    def inject_tenant_context(self, f: Callable) -> Callable:
        """Decorator to inject tenant context into database queries."""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            tenant_id = self.extract_tenant_from_request()
            
            if tenant_id:
                # Store tenant for query injection
                g.current_tenant_id = tenant_id
                
                # Enable query filtering for this session
                db = self.db_session_factory()
                TenantQueryFilter.enable_filtering(db, tenant_id)
            
            return f(*args, **kwargs)
        
        return decorated_function

    def validate_tenant_access(self, school_id_param: str = 'school_id') -> Callable:
        """Decorator to validate tenant access in URL parameters."""
        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not hasattr(g, 'current_tenant_id'):
                    return jsonify({'error': 'Tenant context required'}), 400
                
                # Get school_id from request parameters
                target_school_id = None
                
                if school_id_param in request.view_args:
                    target_school_id = request.view_args[school_id_param]
                elif school_id_param in request.args:
                    target_school_id = request.args[school_id_param]
                elif request.is_json and school_id_param in request.get_json():
                    target_school_id = request.get_json()[school_id_param]
                
                if target_school_id:
                    try:
                        target_school_uuid = uuid.UUID(target_school_id)
                        if target_school_uuid != g.current_tenant_id:
                            return jsonify({
                                'error': 'Access denied: cross-tenant access not allowed',
                                'tenant_id': str(g.current_tenant_id),
                                'requested_tenant_id': target_school_id
                            }), 403
                    except (ValueError, TypeError):
                        return jsonify({'error': 'Invalid tenant ID format'}), 400
                
                return f(*args, **kwargs)
            
            return decorated_function
        return decorator


class TenantQueryFilter:
    """Automatic tenant filtering for database queries."""

    @staticmethod
    def enable_filtering(db: Session, tenant_id: uuid.UUID) -> None:
        """Enable automatic tenant filtering for the session."""
        
        @event.listens_for(db, "before_flush")
        def before_flush(session, context, instances):
            """Ensure all entities have correct tenant_id before flush."""
            for instance in session.new:
                if hasattr(instance, 'school_id'):
                    if instance.school_id is None:
                        instance.school_id = tenant_id
                    elif instance.school_id != tenant_id:
                        raise ValueError(f"Cross-tenant data access detected: {instance.__class__.__name__}")
            
            for instance in session.dirty:
                if hasattr(instance, 'school_id'):
                    if instance.school_id != tenant_id:
                        raise ValueError(f"Cross-tenant data modification detected: {instance.__class__.__name__}")

    @staticmethod
    def add_tenant_filter(query, tenant_id: uuid.UUID, model_class):
        """Add tenant filter to query if model has school_id."""
        if hasattr(model_class, 'school_id'):
            return query.filter(model_class.school_id == tenant_id)
        return query

    @staticmethod
    def validate_tenant_isolation(entity, tenant_id: uuid.UUID) -> bool:
        """Validate entity belongs to current tenant."""
        if hasattr(entity, 'school_id'):
            return entity.school_id == tenant_id
        return True  # Entities without school_id are global


class TenantService:
    """Service for tenant management operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_tenant_by_code(self, tenant_code: str) -> Optional[School]:
        """Get tenant by tenant code."""
        return self.db.execute(
            select(School).where(
                and_(
                    School.tenant_code == tenant_code,
                    School.is_active == True
                )
            )
        ).scalar_one_or_none()

    def get_tenant_by_id(self, tenant_id: uuid.UUID) -> Optional[School]:
        """Get tenant by ID."""
        return self.db.execute(
            select(School).where(
                and_(
                    School.id == tenant_id,
                    School.is_active == True
                )
            )
        ).scalar_one_or_none()

    def validate_tenant_limits(self, tenant_id: uuid.UUID) -> dict:
        """Validate tenant against plan limits."""
        school = self.get_tenant_by_id(tenant_id)
        if not school:
            raise ValueError("Tenant not found")
        
        # Count active students
        student_count = self.db.execute(
            "SELECT COUNT(*) FROM students WHERE school_id = :tenant_id AND status = 'active'",
            {"tenant_id": tenant_id}
        ).scalar()
        
        # Check against plan limits
        limits = {
            'max_students': school.max_students,
            'current_students': student_count,
            'students_remaining': max(0, school.max_students - student_count),
            'plan': school.plan,
            'is_trial_expired': school.trial_ends_at and school.trial_ends_at < datetime.utcnow()
        }
        
        return limits

    def can_create_student(self, tenant_id: uuid.UUID) -> bool:
        """Check if tenant can create more students."""
        limits = self.validate_tenant_limits(tenant_id)
        return limits['students_remaining'] > 0 and not limits['is_trial_expired']

    def get_tenant_stats(self, tenant_id: uuid.UUID) -> dict:
        """Get comprehensive tenant statistics."""
        # Basic counts
        stats = {
            'students': {
                'total': self.db.execute(
                    "SELECT COUNT(*) FROM students WHERE school_id = :tenant_id",
                    {"tenant_id": tenant_id}
                ).scalar(),
                'active': self.db.execute(
                    "SELECT COUNT(*) FROM students WHERE school_id = :tenant_id AND status = 'active'",
                    {"tenant_id": tenant_id}
                ).scalar(),
                'inactive': self.db.execute(
                    "SELECT COUNT(*) FROM students WHERE school_id = :tenant_id AND status = 'inactive'",
                    {"tenant_id": tenant_id}
                ).scalar()
            },
            'teachers': {
                'total': self.db.execute(
                    "SELECT COUNT(*) FROM teachers WHERE school_id = :tenant_id AND is_active = TRUE",
                    {"tenant_id": tenant_id}
                ).scalar()
            },
            'contracts': {
                'active': self.db.execute(
                    "SELECT COUNT(*) FROM contracts WHERE school_id = :tenant_id AND status = 'active'",
                    {"tenant_id": tenant_id}
                ).scalar(),
                'pending': self.db.execute(
                    "SELECT COUNT(*) FROM contracts WHERE school_id = :tenant_id AND status = 'pending_signature'",
                    {"tenant_id": tenant_id}
                ).scalar()
            },
            'payments': {
                'pending': self.db.execute(
                    "SELECT COUNT(*) FROM payments WHERE school_id = :tenant_id AND status = 'pending'",
                    {"tenant_id": tenant_id}
                ).scalar(),
                'overdue': self.db.execute(
                    "SELECT COUNT(*) FROM payments WHERE school_id = :tenant_id AND status = 'overdue'",
                    {"tenant_id": tenant_id}
                ).scalar(),
                'paid_this_month': self.db.execute(
                    """
                    SELECT COUNT(*) FROM payments 
                    WHERE school_id = :tenant_id AND status = 'paid' 
                    AND paid_at >= date_trunc('month', CURRENT_DATE)
                    """,
                    {"tenant_id": tenant_id}
                ).scalar()
            }
        }
        
        return stats


def require_tenant_ownership(model_class):
    """Decorator factory to ensure tenant ownership of entities."""
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, 'current_tenant_id'):
                return jsonify({'error': 'Tenant context required'}), 400
            
            # Get entity ID from request
            entity_id = None
            if 'id' in request.view_args:
                entity_id = request.view_args['id']
            elif 'id' in request.args:
                entity_id = request.args['id']
            elif request.is_json and 'id' in request.get_json():
                entity_id = request.get_json()['id']
            
            if entity_id:
                try:
                    entity_uuid = uuid.UUID(entity_id)
                    db = g.get('db') or get_db_session()
                    
                    # Verify entity belongs to current tenant
                    entity = db.get(model_class, entity_uuid)
                    if not entity:
                        return jsonify({'error': f'{model_class.__name__} not found'}), 404
                    
                    if not TenantQueryFilter.validate_tenant_isolation(entity, g.current_tenant_id):
                        return jsonify({'error': 'Access denied: entity belongs to different tenant'}), 403
                    
                    return f(*args, **kwargs)
                    
                except ValueError:
                    return jsonify({'error': 'Invalid entity ID format'}), 400
                finally:
                    if 'db' not in g:
                        db.close()
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator


# Helper functions for common tenant operations
def get_current_tenant_id() -> Optional[uuid.UUID]:
    """Get current tenant ID from Flask context."""
    return getattr(g, 'current_tenant_id', None)


def validate_tenant_context() -> bool:
    """Validate that tenant context is properly set."""
    return hasattr(g, 'current_tenant_id') and g.current_tenant_id is not None


def add_tenant_filter_to_query(query, model_class):
    """Add tenant filter to query if tenant context exists."""
    tenant_id = get_current_tenant_id()
    if tenant_id and hasattr(model_class, 'school_id'):
        return query.filter(model_class.school_id == tenant_id)
    return query
