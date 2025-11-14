"""Unit tests for StudentsService business rules."""

from __future__ import annotations

from datetime import date

import pytest

from solmaior_backend.db.models.core import Guardian, Student, StudentGuardian
from solmaior_backend.extensions import db
from solmaior_backend.services.exceptions import ValidationError
from solmaior_backend.services.students import StudentsService


@pytest.fixture
def students_service(tenant_context):
    return StudentsService()


@pytest.fixture
def base_student_payload():
    return {
        "name": "Pedro Souza",
        "date_of_birth": date(2012, 7, 15),
        "registration_number": "REG-001",
        "cpf": "98765432100",
        "email": "pedro@example.com",
        "status": "active",
    }


def test_create_student_enforces_unique_registration(students_service, base_student_payload):
    students_service.create_student(base_student_payload)

    with pytest.raises(ValidationError) as exc:
        students_service.create_student(base_student_payload)

    assert "matrícula" in str(exc.value)


def test_create_student_validates_status(students_service, base_student_payload):
    with pytest.raises(ValidationError) as exc:
        students_service.create_student({**base_student_payload, "registration_number": "REG-002", "status": "invalid"})

    assert "Status inválido" in str(exc.value)


def test_delete_student_prevent_when_guardians_linked(students_service, school, base_student_payload):
    student = students_service.create_student(base_student_payload)
    guardian = Guardian(
        school_id=school.id,
        name="Responsável",
        relationship="guardian",
    )
    db.session.add(guardian)
    db.session.flush()

    link = StudentGuardian(student_id=student.id, guardian_id=guardian.id)
    db.session.add(link)
    db.session.commit()

    with pytest.raises(ValidationError):
        students_service.delete_student(student.id)


def test_list_students_filters_by_status(students_service, base_student_payload):
    students_service.create_student(base_student_payload)
    students_service.create_student({**base_student_payload, "registration_number": "REG-003", "cpf": "55544433322", "status": "inactive"})

    result = students_service.list_students(status="inactive")

    assert result["total"] == 1
    assert result["items"][0].status == "inactive"
