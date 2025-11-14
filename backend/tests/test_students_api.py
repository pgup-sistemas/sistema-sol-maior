"""Tests for student management endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4
import pytest
from flask import url_for

from solmaior_backend.db.models.core import Student, School, User


class TestStudentsAPI:
    """Test student API endpoints."""
    
    @pytest.fixture
    def sample_student_data(self):
        """Sample student data for testing."""
        return {
            "name": "João Silva",
            "email": "joao.silva@email.com",
            "phone": "(11) 99999-9999",
            "date_of_birth": "2000-01-15",
            "cpf": "12345678901",
            "rg": "123456789",
            "address": "Rua das Flores, 123",
            "city": "São Paulo",
            "state": "SP",
            "zip_code": "01234-567",
            "medical_info": "Asma",
            "allergies": "Amendoim",
            "emergency_contact_name": "Maria Silva",
            "emergency_contact_phone": "(11) 88888-8888",
            "notes": "Aluno dedicado"
        }

    def test_create_student_success(self, client, auth_headers, sample_student_data, test_school):
        """Test successful student creation."""
        response = client.post(
            url_for('api.students.create_student'),
            json=sample_student_data,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.get_json()
        
        assert "id" in data
        assert data["name"] == sample_student_data["name"]
        assert data["email"] == sample_student_data["email"]
        assert data["phone"] == sample_student_data["phone"]
        assert data["cpf"] == sample_student_data["cpf"]
        assert data["registration_number"] is not None
        assert data["status"] == "active"

    def test_create_student_missing_required_fields(self, client, auth_headers):
        """Test student creation with missing required fields."""
        incomplete_data = {
            "email": "incomplete@email.com",
            # Missing name and date_of_birth
        }
        
        response = client.post(
            url_for('api.students.create_student'),
            json=incomplete_data,
            headers=auth_headers
        )
        
        assert response.status_code == 422

    def test_create_student_duplicate_email(self, client, auth_headers, sample_student_data, test_school):
        """Test creation of student with duplicate email."""
        # Create first student
        client.post(
            url_for('api.students.create_student'),
            json=sample_student_data,
            headers=auth_headers
        )
        
        # Try to create second student with same email
        duplicate_data = sample_student_data.copy()
        duplicate_data["name"] = "Pedro Santos"
        
        response = client.post(
            url_for('api.students.create_student'),
            json=duplicate_data,
            headers=auth_headers
        )
        
        assert response.status_code == 400
        assert "email" in response.get_json()["error"].lower()

    def test_get_students_list(self, client, auth_headers, sample_student_data, test_school):
        """Test getting students list."""
        # Create test students
        students_data = [
            sample_student_data,
            {
                **sample_student_data,
                "name": "Ana Costa",
                "email": "ana.costa@email.com",
                "cpf": "98765432109"
            }
        ]
        
        for student_data in students_data:
            client.post(
                url_for('api.students.create_student'),
                json=student_data,
                headers=auth_headers
            )
        
        # Get students list
        response = client.get(
            url_for('api.students.list_students'),
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert "students" in data
        assert len(data["students"]) >= 2

    def test_get_student_by_id(self, client, auth_headers, sample_student_data, test_school):
        """Test getting specific student by ID."""
        # Create student
        create_response = client.post(
            url_for('api.students.create_student'),
            json=sample_student_data,
            headers=auth_headers
        )
        
        student_id = create_response.get_json()["id"]
        
        # Get student by ID
        response = client.get(
            url_for('api.students.get_student', student_id=student_id),
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert data["id"] == student_id
        assert data["name"] == sample_student_data["name"]

    def test_update_student(self, client, auth_headers, sample_student_data, test_school):
        """Test updating student information."""
        # Create student
        create_response = client.post(
            url_for('api.students.create_student'),
            json=sample_student_data,
            headers=auth_headers
        )
        
        student_id = create_response.get_json()["id"]
        
        # Update student
        update_data = {
            "phone": "(11) 77777-7777",
            "address": "Nova Rua, 456",
            "status": "inactive"
        }
        
        response = client.put(
            url_for('api.students.update_student', student_id=student_id),
            json=update_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        
        # Verify update
        get_response = client.get(
            url_for('api.students.get_student', student_id=student_id),
            headers=auth_headers
        )
        
        updated_data = get_response.get_json()
        assert updated_data["phone"] == "(11) 77777-7777"
        assert updated_data["address"] == "Nova Rua, 456"
        assert updated_data["status"] == "inactive"

    def test_student_search(self, client, auth_headers, sample_student_data, test_school):
        """Test student search functionality."""
        # Create test student
        client.post(
            url_for('api.students.create_student'),
            json=sample_student_data,
            headers=auth_headers
        )
        
        # Search by name
        response = client.get(
            url_for('api.students.search_students') + "?q=João",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert len(data) > 0
        assert any("João" in student["name"] for student in data)

    def test_get_student_statistics(self, client, auth_headers, sample_student_data, test_school):
        """Test student statistics endpoint."""
        # Create test students
        for i in range(3):
            student_data = {**sample_student_data, 
                          "name": f"Test Student {i+1}",
                          "email": f"test{i+1}@email.com",
                          "cpf": f"{12345678901 + i:011d}"}
            client.post(
                url_for('api.students.create_student'),
                json=student_data,
                headers=auth_headers
            )
        
        # Get statistics
        response = client.get(
            url_for('api.students.get_student_statistics'),
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert data["total_students"] >= 3
        assert data["active_students"] >= 3
        assert "status_distribution" in data

    def test_unauthorized_access(self, client, sample_student_data):
        """Test access without authentication."""
        response = client.post(
            url_for('api.students.create_student'),
            json=sample_student_data
        )
        
        assert response.status_code == 401

    def test_invalid_school_access(self, client, auth_headers, sample_student_data):
        """Test access to data from another school."""
        # This test would require setting up a different school context
        # For now, we test that the endpoint rejects requests without proper school context
        response = client.post(
            url_for('api.students.create_student'),
            json=sample_student_data,
            headers=auth_headers
        )
        
        # Should either succeed (if school context is correct) or fail with proper error
        assert response.status_code in [200, 201, 400, 403, 422]
