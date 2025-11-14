"""Unit tests for ContractService."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from solmaior_backend.db.models.core import Contract, Course, Guardian, Student, User
from solmaior_backend.extensions import db
from solmaior_backend.services.contracts import ContractService
from solmaior_backend.services.exceptions import ValidationError


@pytest.fixture
def contract_service(tenant_context):
    return ContractService()


@pytest.fixture
def student(school):
    record = Student(
        school_id=school.id,
        name="Aluno Contrato",
        date_of_birth=date(2010, 1, 1),
        status="active",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def course(school):
    record = Course(
        school_id=school.id,
        name="Piano Básico",
        instrument="piano",
        level="beginner",
        lesson_duration=60,
        lessons_per_week=1,
        duration_weeks=12,
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def guardian(school):
    record = Guardian(
        school_id=school.id,
        name="Responsável",
        relationship="mother",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def signer_user(school):
    record = User(
        school_id=school.id,
        role="admin",
        name="Assinante",
        email=f"assinante-{uuid4().hex[:6]}@example.com",
        password_hash="hashed",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def base_payload(student, course, guardian):
    return {
        "student_id": student.id,
        "course_id": course.id,
        "guardian_id": guardian.id,
        "start_date": date(2025, 1, 1),
        "end_date": date(2025, 12, 31),
        "monthly_amount": Decimal("500.00"),
        "enrollment_fee": Decimal("100.00"),
        "material_fee": Decimal("50.00"),
        "discount_percentage": Decimal("5.00"),
        "payment_day": 5,
        "notes": "Contrato anual",
        "status": "draft",
    }


def test_create_and_get_contract(contract_service, base_payload):
    contract = contract_service.create_contract(base_payload)

    fetched = contract_service.get_contract(contract.id)
    assert fetched.id == contract.id
    assert fetched.monthly_amount == Decimal("500.00")


def test_list_contracts_filters(contract_service, base_payload):
    contract_service.create_contract(base_payload)
    base_payload["status"] = "pending_signature"
    contract_service.create_contract(base_payload)

    pending = contract_service.list_contracts(status=["pending_signature"])
    assert all(item.status == "pending_signature" for item in pending)


def test_update_contract_status_validation(contract_service, base_payload):
    contract = contract_service.create_contract(base_payload)

    with pytest.raises(ValidationError):
        contract_service.update_contract(contract.id, {"status": "active"})

    updated = contract_service.update_contract(contract.id, {"status": "pending_signature"})
    assert updated.status == "pending_signature"


def test_sign_contract(contract_service, base_payload, signer_user):
    contract = contract_service.create_contract(base_payload | {"status": "pending_signature"})

    signed = contract_service.sign_contract(contract.id, signed_by=signer_user.id, ip_address="127.0.0.1")

    assert signed.status == "signed"
    assert signed.signed_by_id == signer_user.id
    assert signed.signed_at is not None
    assert signed.ip_address == "127.0.0.1"


def test_cancel_contract(contract_service, base_payload):
    contract = contract_service.create_contract(base_payload)

    cancelled = contract_service.cancel_contract(contract.id, reason="Solicitação do aluno")
    assert cancelled.status == "cancelled"
    assert "Solicitação do aluno" in (cancelled.notes or "")


def test_generate_pdf_stub(contract_service, base_payload):
    contract = contract_service.create_contract(base_payload)

    pdf_url = contract_service.generate_pdf_stub(contract.id)
    assert pdf_url.endswith(f"{contract.id}.pdf")

    # second call should return same url
    assert contract_service.generate_pdf_stub(contract.id) == pdf_url


def test_sign_contract_invalid_status(contract_service, base_payload, signer_user):
    contract = contract_service.create_contract(base_payload)
    contract.status = "cancelled"
    db.session.flush()

    with pytest.raises(ValidationError):
        contract_service.sign_contract(contract.id, signed_by=signer_user.id)
