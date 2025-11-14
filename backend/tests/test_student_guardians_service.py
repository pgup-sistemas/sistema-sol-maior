"""Unit tests for StudentGuardiansService business rules."""

from __future__ import annotations

from datetime import date

import pytest

from solmaior_backend.db.models.core import Guardian, Student
from solmaior_backend.extensions import db
from solmaior_backend.services.exceptions import ValidationError
from solmaior_backend.services.guardians import GuardiansService
from solmaior_backend.services.student_guardians import StudentGuardiansService
from solmaior_backend.services.students import StudentsService


@pytest.fixture
def students_service(tenant_context):
    return StudentsService()


@pytest.fixture
def guardians_service(tenant_context):
    return GuardiansService()


@pytest.fixture
def links_service(tenant_context):
    return StudentGuardiansService()


@pytest.fixture
def student(students_service):
    return students_service.create_student(
        {
            "name": "Pedro Souza",
            "date_of_birth": date(2012, 7, 15),
            "registration_number": "REG-100",
            "status": "active",
        }
    )


@pytest.fixture
def guardian(guardians_service):
    return guardians_service.create_guardian(
        {
            "name": "Maria Souza",
            "relationship": "mother",
            "cpf": "12345678901",
        }
    )


def test_create_link_success(links_service, student, guardian):
    link = links_service.create_link(
        {
            "student_id": student.id,
            "guardian_id": guardian.id,
            "is_primary": True,
            "is_financial_responsible": True,
        }
    )

    assert link.student_id == student.id
    assert link.guardian_id == guardian.id
    assert link.is_primary


def test_create_link_prevents_duplicate_primary(links_service, student, guardian):
    other_guardian = Guardian(
        school_id=guardian.school_id,
        name="João Souza",
        relationship="father",
        cpf="98765432100",
    )
    db.session.add(other_guardian)
    db.session.commit()

    links_service.create_link(
        {
            "student_id": student.id,
            "guardian_id": guardian.id,
            "is_primary": True,
        }
    )

    with pytest.raises(ValidationError):
        links_service.create_link(
            {
                "student_id": student.id,
                "guardian_id": other_guardian.id,
                "is_primary": True,
            }
        )


def test_delete_link_ensures_responsible_remains(links_service, student, guardian):
    link = links_service.create_link(
        {
            "student_id": student.id,
            "guardian_id": guardian.id,
            "is_financial_responsible": True,
        }
    )

    with pytest.raises(ValidationError):
        links_service.delete_link(link.id)
