"""Tests for core entities and multi-tenancy."""

import pytest
import json
from unittest.mock import patch

from solmaior_backend.services.core_entities import SchoolService, UserService, GuardianService, StudentService
from solmaior_backend.middleware.tenant import TenantMiddleware, TenantService
from solmaior_backend.api.schemas.core import (
    SchoolCreate, UserCreate, GuardianCreate, StudentCreate
)


class TestSchoolService:
    """Test school service operations."""

    def test_create_school_success(self, db_session):
        """Test successful school creation."""
        school_service = SchoolService(db_session)
        
        school_data = {
            "name": "Test Music School",
            "tenant_code": "test-school",
            "contact_email": "test@example.com",
            "city": "São Paulo",
            "state": "SP"
        }
        
        school = school_service.create_school(school_data)
        
        assert school.id is not None
        assert school.name == "Test Music School"
        assert school.tenant_code == "test-school"
        assert school.contact_email == "test@example.com"
        assert school.is_active is True

    def test_get_school_by_tenant_code(self, db_session, demo_school):
        """Test getting school by tenant code."""
        school_service = SchoolService(db_session)
        
        school = school_service.get_school_by_tenant_code("demo")
        
        assert school is not None
        assert school.id == demo_school.id
        assert school.name == demo_school.name

    def test_get_school_stats(self, db_session, demo_school):
        """Test getting school statistics."""
        school_service = SchoolService(db_session)
        
        stats = school_service.get_school_stats(demo_school.id)
        
        assert 'students' in stats
        assert 'teachers' in stats
        assert 'contracts' in stats
        assert 'payments' in stats
        assert isinstance(stats['students']['total'], int)


class TestUserService:
    """Test user service operations."""

    def test_create_user_success(self, db_session, demo_school):
        """Test successful user creation."""
        user_service = UserService(db_session)
        
        user_data = {
            "name": "Test User",
            "email": "testuser@example.com",
            "password": "TestPassword@123",
            "role": "teacher"
        }
        
        user = user_service.create_user(user_data, demo_school.id)
        
        assert user.id is not None
        assert user.name == "Test User"
        assert user.email == "testuser@example.com"
        assert user.role == "teacher"
        assert user.school_id == demo_school.id
        assert user.is_active is True
        assert user.password_hash != "TestPassword@123"  # Should be hashed

    def test_get_user_by_email(self, db_session, demo_user):
        """Test getting user by email."""
        user_service = UserService(db_session)
        
        user = user_service.get_user_by_email("admin@demo.com")
        
        assert user is not None
        assert user.id == demo_user.id
        assert user.email == "admin@demo.com"

    def test_get_users_by_school_with_role_filter(self, db_session, demo_school, demo_user):
        """Test getting users by school with role filter."""
        user_service = UserService(db_session)
        
        users, total = user_service.get_users_by_school(demo_school.id, role="admin")
        
        assert len(users) >= 1
        assert total >= 1
        assert all(user.role == "admin" for user in users)

    def test_update_user(self, db_session, demo_user):
        """Test updating user information."""
        user_service = UserService(db_session)
        
        update_data = {
            "name": "Updated Admin Name",
            "phone": "+55 11 99999-9999"
        }
        
        user = user_service.update_user(demo_user.id, update_data)
        
        assert user is not None
        assert user.name == "Updated Admin Name"
        assert user.phone == "+55 11 99999-9999"

    def test_deactivate_user(self, db_session, demo_user):
        """Test deactivating user."""
        user_service = UserService(db_session)
        
        success = user_service.deactivate_user(demo_user.id)
        
        assert success is True
        
        # Verify user is deactivated
        user = user_service.get_user_by_id(demo_user.id)
        assert user.is_active is False


class TestGuardianService:
    """Test guardian service operations."""

    def test_create_guardian_success(self, db_session, demo_school):
        """Test successful guardian creation."""
        guardian_service = GuardianService(db_session)
        
        guardian_data = GuardianCreate(
            name="Test Guardian",
            relationship="father",
            phone="+55 11 88888-8888",
            email="guardian@example.com"
        )
        
        guardian = guardian_service.create_guardian(guardian_data, demo_school.id)
        
        assert guardian.id is not None
        assert guardian.name == "Test Guardian"
        assert guardian.relationship == "father"
        assert guardian.school_id == demo_school.id

    def test_get_guardians_by_school(self, db_session, demo_school):
        """Test getting guardians by school."""
        guardian_service = GuardianService(db_session)
        
        guardians, total = guardian_service.get_guardians_by_school(demo_school.id)
        
        assert isinstance(guardians, list)
        assert isinstance(total, int)

    def test_update_guardian(self, db_session, demo_school):
        """Test updating guardian information."""
        guardian_service = GuardianService(db_session)
        
        # Create guardian first
        guardian_data = GuardianCreate(
            name="Test Guardian",
            relationship="mother"
        )
        guardian = guardian_service.create_guardian(guardian_data, demo_school.id)
        
        # Update guardian
        update_data = {
            "name": "Updated Guardian Name",
            "phone": "+55 11 77777-7777"
        }
        
        updated_guardian = guardian_service.update_guardian(guardian.id, update_data)
        
        assert updated_guardian is not None
        assert updated_guardian.name == "Updated Guardian Name"
        assert updated_guardian.phone == "+55 11 77777-7777"


class TestStudentService:
    """Test student service operations."""

    def test_create_student_success(self, db_session, demo_school):
        """Test successful student creation."""
        student_service = StudentService(db_session)
        
        student_data = StudentCreate(
            name="Test Student",
            date_of_birth="2010-01-01",
            email="student@example.com",
            phone="+55 11 66666-6666"
        )
        
        student = student_service.create_student(student_data, demo_school.id)
        
        assert student.id is not None
        assert student.name == "Test Student"
        assert student.school_id == demo_school.id
        assert student.registration_number is not None  # Should be auto-generated
        assert student.status == "active"

    def test_get_students_by_school(self, db_session, demo_school):
        """Test getting students by school."""
        student_service = StudentService(db_session)
        
        students, total = student_service.get_students_by_school(demo_school.id)
        
        assert isinstance(students, list)
        assert isinstance(total, int)

    def test_change_student_status(self, db_session, demo_school):
        """Test changing student status."""
        student_service = StudentService(db_session)
        
        # Create student first
        student_data = StudentCreate(
            name="Test Student",
            date_of_birth="2010-01-01"
        )
        student = student_service.create_student(student_data, demo_school.id)
        
        # Change status
        updated_student = student_service.change_student_status(student.id, "inactive")
        
        assert updated_student is not None
        assert updated_student.status == "inactive"

    def test_search_students(self, db_session, demo_school):
        """Test searching students."""
        student_service = StudentService(db_session)
        
        # Create test student
        student_data = StudentCreate(
            name="John Doe Student",
            date_of_birth="2010-01-01"
        )
        student_service.create_student(student_data, demo_school.id)
        
        # Search for student
        students, total = student_service.search_students(demo_school.id, "John")
        
        assert len(students) >= 1
        assert total >= 1
        assert all("john" in student.name.lower() for student in students)


class TestTenantMiddleware:
    """Test tenant middleware functionality."""

    def test_extract_tenant_from_header(self, client, demo_school):
        """Test extracting tenant from X-School-Id header."""
        tenant_middleware = TenantMiddleware(lambda: None)
        
        with client.application.test_request_context(
            headers={'X-School-Id': str(demo_school.id)}
        ):
            tenant_id = tenant_middleware.extract_tenant_from_request()
            assert tenant_id == demo_school.id

    def test_extract_tenant_from_tenant_code(self, client, demo_school):
        """Test extracting tenant from X-Tenant-Code header."""
        tenant_middleware = TenantMiddleware(get_db_session())
        
        with client.application.test_request_context(
            headers={'X-Tenant-Code': 'demo'}
        ):
            tenant_id = tenant_middleware.extract_tenant_from_request()
            assert tenant_id == demo_school.id

    def test_is_tenant_optional_path(self, client):
        """Test checking if path allows optional tenant."""
        tenant_middleware = TenantMiddleware(lambda: None)
        
        with client.application.test_request_context('/healthz'):
            assert tenant_middleware.is_tenant_optional_path() is True
        
        with client.application.test_request_context('/api/v1/students'):
            assert tenant_middleware.is_tenant_optional_path() is False


class TestTenantService:
    """Test tenant service operations."""

    def test_get_tenant_by_code(self, db_session, demo_school):
        """Test getting tenant by code."""
        tenant_service = TenantService(db_session)
        
        tenant = tenant_service.get_tenant_by_code("demo")
        
        assert tenant is not None
        assert tenant.id == demo_school.id

    def test_validate_tenant_limits(self, db_session, demo_school):
        """Test validating tenant against plan limits."""
        tenant_service = TenantService(db_session)
        
        limits = tenant_service.validate_tenant_limits(demo_school.id)
        
        assert 'max_students' in limits
        assert 'current_students' in limits
        assert 'students_remaining' in limits
        assert 'plan' in limits
        assert limits['max_students'] == demo_school.max_students

    def test_can_create_student(self, db_session, demo_school):
        """Test checking if tenant can create more students."""
        tenant_service = TenantService(db_session)
        
        can_create = tenant_service.can_create_student(demo_school.id)
        
        assert isinstance(can_create, bool)

    def test_get_tenant_stats(self, db_session, demo_school):
        """Test getting comprehensive tenant statistics."""
        tenant_service = TenantService(db_session)
        
        stats = tenant_service.get_tenant_stats(demo_school.id)
        
        assert 'students' in stats
        assert 'teachers' in stats
        assert 'contracts' in stats
        assert 'payments' in stats
        assert 'total' in stats['students']
        assert 'active' in stats['students']


class TestCoreEntitiesAPI:
    """Test core entities API endpoints."""

    def test_create_school_api(self, client, db_session):
        """Test school creation via API."""
        school_data = {
            "name": "API Test School",
            "tenant_code": "api-test-school",
            "contact_email": "api@example.com",
            "city": "São Paulo",
            "state": "SP"
        }
        
        # Mock authentication as admin
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_role'):
                response = client.post(
                    '/api/v1/core/schools',
                    data=json.dumps(school_data),
                    content_type='application/json'
                )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['name'] == "API Test School"
        assert data['tenant_code'] == "api-test-school"

    def test_create_user_api(self, client, db_session, demo_school):
        """Test user creation via API."""
        user_data = {
            "name": "API Test User",
            "email": "apiuser@example.com",
            "password": "ApiPassword@123",
            "role": "teacher"
        }
        
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    
                    response = client.post(
                        '/api/v1/core/users',
                        data=json.dumps(user_data),
                        content_type='application/json'
                    )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['name'] == "API Test User"
        assert data['email'] == "apiuser@example.com"
        assert data['role'] == "teacher"

    def test_create_student_api(self, client, db_session, demo_school):
        """Test student creation via API."""
        student_data = {
            "name": "API Test Student",
            "date_of_birth": "2010-01-01",
            "email": "apistudent@example.com",
            "phone": "+55 11 55555-5555"
        }
        
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    
                    response = client.post(
                        '/api/v1/core/students',
                        data=json.dumps(student_data),
                        content_type='application/json'
                    )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['name'] == "API Test Student"
        assert data['email'] == "apistudent@example.com"
        assert data['status'] == "active"
        assert data['registration_number'] is not None

    def test_list_students_api(self, client, db_session, demo_school):
        """Test listing students via API."""
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    
                    response = client.get('/api/v1/core/students')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'items' in data
        assert 'total' in data
        assert 'page' in data
        assert 'page_size' in data
        assert isinstance(data['items'], list)

    def test_cross_tenant_access_denied(self, client, db_session, demo_school):
        """Test that cross-tenant access is denied."""
        other_school_id = "00000000-0000-0000-0000-000000000000"
        
        # Mock authentication with different tenant
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('flask.g') as mock_g:
                mock_g.current_school_id = other_school_id
                
                response = client.get(f'/api/v1/core/students/{demo_school.id}')
        
        assert response.status_code == 403
        data = json.loads(response.data)
        assert 'cross-tenant access not allowed' in data['error'].lower()
