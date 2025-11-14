"""Tests for authentication API endpoints."""

import pytest
import json
from unittest.mock import patch

from solmaior_backend.services.auth import AuthService
from solmaior_backend.api.schemas.auth import LoginRequest, RegisterRequest


class TestAuthAPI:
    """Test authentication API endpoints."""

    def test_login_success(self, client, db_session, demo_school, demo_user):
        """Test successful login."""
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456",
            "tenant_code": "demo"
        }
        
        response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['token_type'] == 'bearer'
        assert 'user' in data
        assert 'school' in data
        assert 'permissions' in data
        assert data['user']['email'] == 'admin@demo.com'
        assert data['user']['role'] == 'admin'
        assert '*' in data['permissions']  # Admin has all permissions

    def test_login_invalid_credentials(self, client, db_session):
        """Test login with invalid credentials."""
        login_data = {
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
        
        response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_login_missing_tenant_code(self, client, db_session, demo_user):
        """Test login without tenant code when required."""
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456"
        }
        
        response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        # Should still work if tenant_code is optional
        assert response.status_code == 200

    def test_register_success(self, client, db_session, demo_school):
        """Test successful user registration."""
        register_data = {
            "name": "Novo Aluno",
            "email": "novoaluno@demo.com",
            "password": "NovaSenha@123",
            "confirm_password": "NovaSenha@123",
            "tenant_code": "demo"
        }
        
        response = client.post(
            '/api/v1/auth/register',
            data=json.dumps(register_data),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        
        assert 'access_token' in data
        assert 'user' in data
        assert data['user']['email'] == 'novoaluno@demo.com'
        assert data['user']['role'] == 'student'  # Default role

    def test_register_invalid_tenant_code(self, client, db_session):
        """Test registration with invalid tenant code."""
        register_data = {
            "name": "Novo Aluno",
            "email": "novoaluno@demo.com",
            "password": "NovaSenha@123",
            "confirm_password": "NovaSenha@123",
            "tenant_code": "invalid"
        }
        
        response = client.post(
            '/api/v1/auth/register',
            data=json.dumps(register_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_register_password_mismatch(self, client, db_session, demo_school):
        """Test registration with password mismatch."""
        register_data = {
            "name": "Novo Aluno",
            "email": "novoaluno@demo.com",
            "password": "NovaSenha@123",
            "confirm_password": "DiferenteSenha@123",
            "tenant_code": "demo"
        }
        
        response = client.post(
            '/api/v1/auth/register',
            data=json.dumps(register_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Passwords do not match' in data['error']

    def test_register_weak_password(self, client, db_session, demo_school):
        """Test registration with weak password."""
        register_data = {
            "name": "Novo Aluno",
            "email": "novoaluno@demo.com",
            "password": "123",
            "confirm_password": "123",
            "tenant_code": "demo"
        }
        
        response = client.post(
            '/api/v1/auth/register',
            data=json.dumps(register_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Password must be at least 8 characters long' in data['error']

    def test_refresh_token_success(self, client, db_session, demo_user):
        """Test successful token refresh."""
        # First login to get tokens
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456",
            "tenant_code": "demo"
        }
        
        login_response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        login_data = json.loads(login_response.data)
        refresh_token = login_data['refresh_token']
        
        # Now refresh the token
        refresh_data = {
            "refresh_token": refresh_token
        }
        
        response = client.post(
            '/api/v1/auth/refresh',
            data=json.dumps(refresh_data),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['token_type'] == 'bearer'
        # New tokens should be different
        assert data['access_token'] != login_data['access_token']
        assert data['refresh_token'] != login_data['refresh_token']

    def test_refresh_token_invalid(self, client, db_session):
        """Test refresh with invalid token."""
        refresh_data = {
            "refresh_token": "invalid_token"
        }
        
        response = client.post(
            '/api/v1/auth/refresh',
            data=json.dumps(refresh_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_get_current_user(self, client, db_session, demo_user):
        """Test getting current user information."""
        # Login first
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456",
            "tenant_code": "demo"
        }
        
        login_response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        login_data = json.loads(login_response.data)
        access_token = login_data['access_token']
        
        # Get current user
        headers = {'Authorization': f'Bearer {access_token}'}
        response = client.get('/api/v1/auth/me', headers=headers)
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert 'user' in data
        assert 'school' in data
        assert 'permissions' in data
        assert 'role' in data
        assert data['user']['email'] == 'admin@demo.com'
        assert data['role'] == 'admin'

    def test_get_current_user_unauthorized(self, client, db_session):
        """Test getting current user without authentication."""
        response = client.get('/api/v1/auth/me')
        
        assert response.status_code == 401
        data = json.loads(response.data)
        assert 'error' in data

    def test_logout_success(self, client, db_session, demo_user):
        """Test successful logout."""
        # Login first
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456",
            "tenant_code": "demo"
        }
        
        login_response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        login_data = json.loads(login_response.data)
        access_token = login_data['access_token']
        refresh_token = login_data['refresh_token']
        
        # Logout
        headers = {'Authorization': f'Bearer {access_token}'}
        logout_data = {
            "refresh_token": refresh_token
        }
        
        response = client.post(
            '/api/v1/auth/logout',
            data=json.dumps(logout_data),
            content_type='application/json',
            headers=headers
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert 'message' in data
        assert 'revoked_sessions' in data
        assert data['revoked_sessions'] >= 1

    def test_change_password_success(self, client, db_session, demo_user):
        """Test successful password change."""
        # Login first
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456",
            "tenant_code": "demo"
        }
        
        login_response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        login_data = json.loads(login_response.data)
        access_token = login_data['access_token']
        
        # Change password
        headers = {'Authorization': f'Bearer {access_token}'}
        password_data = {
            "current_password": "Admin@123456",
            "new_password": "NovaSenha@123456",
            "confirm_password": "NovaSenha@123456"
        }
        
        response = client.post(
            '/api/v1/auth/change-password',
            data=json.dumps(password_data),
            content_type='application/json',
            headers=headers
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'Password changed successfully' in data['message']

    def test_change_password_wrong_current(self, client, db_session, demo_user):
        """Test password change with wrong current password."""
        # Login first
        login_data = {
            "email": "admin@demo.com",
            "password": "Admin@123456",
            "tenant_code": "demo"
        }
        
        login_response = client.post(
            '/api/v1/auth/login',
            data=json.dumps(login_data),
            content_type='application/json'
        )
        
        login_data = json.loads(login_response.data)
        access_token = login_data['access_token']
        
        # Try to change password with wrong current password
        headers = {'Authorization': f'Bearer {access_token}'}
        password_data = {
            "current_password": "WrongPassword@123",
            "new_password": "NovaSenha@123456",
            "confirm_password": "NovaSenha@123456"
        }
        
        response = client.post(
            '/api/v1/auth/change-password',
            data=json.dumps(password_data),
            content_type='application/json',
            headers=headers
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Current password is incorrect' in data['error']


class TestAuthService:
    """Test authentication service methods."""

    def test_hash_password(self, db_session):
        """Test password hashing."""
        auth_service = AuthService(db_session)
        password = "TestPassword@123"
        
        hashed = auth_service._hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 50  # bcrypt hashes are long
        assert auth_service._verify_password(password, hashed)

    def test_verify_password_wrong(self, db_session):
        """Test password verification with wrong password."""
        auth_service = AuthService(db_session)
        password = "TestPassword@123"
        wrong_password = "WrongPassword@123"
        
        hashed = auth_service._hash_password(password)
        
        assert not auth_service._verify_password(wrong_password, hashed)

    def test_generate_tokens(self, db_session, demo_user, demo_school):
        """Test JWT token generation."""
        auth_service = AuthService(db_session)
        
        access_token, refresh_token = auth_service._generate_tokens(demo_user, demo_school)
        
        assert access_token
        assert refresh_token
        assert access_token != refresh_token
        
        # Verify access token
        access_payload = auth_service._verify_jwt_token(
            access_token, 
            auth_service.settings.jwt_secret_key
        )
        assert access_payload['type'] == 'access'
        assert access_payload['sub'] == str(demo_user.id)
        assert access_payload['school_id'] == str(demo_school.id)
        
        # Verify refresh token
        refresh_payload = auth_service._verify_jwt_token(
            refresh_token,
            auth_service.settings.jwt_refresh_secret_key
        )
        assert refresh_payload['type'] == 'refresh'
        assert refresh_payload['sub'] == str(demo_user.id)

    def test_get_user_permissions(self, db_session):
        """Test getting user permissions."""
        auth_service = AuthService(db_session)
        
        # Test admin permissions
        admin_permissions = auth_service._get_user_permissions('admin')
        assert '*' in admin_permissions
        
        # Test teacher permissions
        teacher_permissions = auth_service._get_user_permissions('teacher')
        assert 'students.read_assigned' in teacher_permissions
        assert 'lessons.read_own' in teacher_permissions
        assert '*' not in teacher_permissions
        
        # Test non-existent role
        unknown_permissions = auth_service._get_user_permissions('unknown')
        assert unknown_permissions == []
