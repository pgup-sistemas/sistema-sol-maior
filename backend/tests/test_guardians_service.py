"""Unit tests for GuardiansService business rules."""

from __future__ import annotations

from datetime import date

import pytest

from solmaior_backend.db.models.core import Guardian, Student, StudentGuardian
from solmaior_backend.extensions import db
from solmaior_backend.services.exceptions import ValidationError
from solmaior_backend.services.guardians import GuardiansService


@pytest.fixture
def guardians_service(tenant_context):
    return GuardiansService()


@pytest.fixture
def guardian(school):
    guardian = Guardian(
        school_id=school.id,
        name="Maria Silva",
        relationship="mother",
        cpf="12345678901",
        phone="11999999999",
        email="maria@example.com",
    )
    db.session.add(guardian)
    db.session.commit()
    return guardian


@pytest.fixture
def student(school):
    student = Student(
        school_id=school.id,
        name="João Silva",
        date_of_birth=date(2010, 5, 1),
        status="active",
    )
    db.session.add(student)
    db.session.commit()
    return student


def test_create_guardian_enforces_unique_cpf(guardians_service):
    payload = {
        "name": "Maria Souza",
        "relationship": "mother",
        "cpf": "12345678901",
        "email": "maria.souza@example.com",
    }

    guardians_service.create_guardian(payload)

    with pytest.raises(ValidationError) as exc:
        guardians_service.create_guardian(payload)

    assert "CPF" in str(exc.value)


def test_delete_guardian_requires_other_financial_responsible(guardians_service, guardian, student):
    link = StudentGuardian(
        student_id=student.id,
        guardian_id=guardian.id,
        is_financial_responsible=True,
    )
    db.session.add(link)
    db.session.commit()

    with pytest.raises(ValidationError) as exc:
        guardians_service.delete_guardian(guardian.id)

    assert "responsável financeiro" in str(exc.value)


def test_update_guardian_allows_partial_fields(guardians_service, guardian):
    updated = guardians_service.update_guardian(guardian.id, {"phone": "11888888888"})

    assert updated.phone == "11888888888"
    assert updated.name == guardian.name


def test_list_guardians_filters_by_search(guardians_service, guardian):
    result = guardians_service.list_guardians(search="Maria")

    assert result["total"] == 1
    assert result["items"][0].id == guardian.id
