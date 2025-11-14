"""Integration tests for contract endpoints."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from solmaior_backend.db.models.core import Course, Guardian, Student, User
from solmaior_backend.extensions import db


@pytest.fixture
def contract_dependencies(school):
    student = Student(
        school_id=school.id,
        name="Aluno API",
        date_of_birth=date(2010, 1, 1),
        status="active",
    )
    course = Course(
        school_id=school.id,
        name="Violino Básico",
        instrument="violin",
        level="beginner",
        lesson_duration=60,
        lessons_per_week=1,
        duration_weeks=12,
    )
    guardian = Guardian(
        school_id=school.id,
        name="Responsável API",
        relationship="father",
    )
    signer = User(
        school_id=school.id,
        role="admin",
        name="Signer",
        email=f"signer-{uuid4().hex[:6]}@example.com",
        password_hash="hashed",
    )
    db.session.add_all([student, course, guardian, signer])
    db.session.commit()
    return {
        "student": student,
        "course": course,
        "guardian": guardian,
        "signer": signer,
    }


def _payload(deps):
    return {
        "student_id": str(deps["student"].id),
        "course_id": str(deps["course"].id),
        "guardian_id": str(deps["guardian"].id),
        "start_date": "2025-01-01",
        "end_date": "2025-12-31",
        "monthly_amount": "500.00",
        "enrollment_fee": "100.00",
        "material_fee": "50.00",
        "discount_percentage": "5.00",
        "payment_day": 5,
        "status": "pending_signature",
    }


def test_create_and_fetch_contract(client, tenant_headers, contract_dependencies):
    response = client.post("/api/contracts/", json=_payload(contract_dependencies), headers=tenant_headers())
    assert response.status_code == 201
    contract_id = response.get_json()["id"]

    get_resp = client.get(f"/api/contracts/{contract_id}", headers=tenant_headers())
    assert get_resp.status_code == 200
    body = get_resp.get_json()
    assert body["monthly_amount"] == "500.00"


def test_list_contracts_with_filters(client, tenant_headers, contract_dependencies):
    client.post("/api/contracts/", json=_payload(contract_dependencies), headers=tenant_headers())

    deps = contract_dependencies
    payload = _payload(deps)
    payload["status"] = "draft"
    client.post("/api/contracts/", json=payload, headers=tenant_headers())

    list_resp = client.get(
        "/api/contracts/",
        query_string={"status": ["draft"]},
        headers=tenant_headers(),
    )
    assert list_resp.status_code == 200
    items = list_resp.get_json()["items"]
    assert all(item["status"] == "draft" for item in items)


def test_update_contract(client, tenant_headers, contract_dependencies):
    create = client.post("/api/contracts/", json=_payload(contract_dependencies), headers=tenant_headers())
    contract_id = create.get_json()["id"]

    update_resp = client.put(
        f"/api/contracts/{contract_id}",
        json={"notes": "Atualizado", "status": "pending_signature"},
        headers=tenant_headers(),
    )
    assert update_resp.status_code == 200
    assert update_resp.get_json()["notes"] == "Atualizado"


def test_sign_contract(client, tenant_headers, contract_dependencies):
    deps = contract_dependencies
    create = client.post("/api/contracts/", json=_payload(deps), headers=tenant_headers())
    contract_id = create.get_json()["id"]

    sign_resp = client.post(
        f"/api/contracts/{contract_id}/sign",
        json={"signed_by": str(deps["signer"].id), "ip_address": "127.0.0.1"},
        headers=tenant_headers(),
    )
    assert sign_resp.status_code == 200
    assert sign_resp.get_json()["status"] == "signed"


def test_generate_pdf(client, tenant_headers, contract_dependencies):
    create = client.post("/api/contracts/", json=_payload(contract_dependencies), headers=tenant_headers())
    contract_id = create.get_json()["id"]

    pdf_resp = client.get(f"/api/contracts/{contract_id}/pdf", headers=tenant_headers())
    assert pdf_resp.status_code == 200
    assert pdf_resp.get_json()["pdf_document_url"].endswith(f"{contract_id}.pdf")


def test_cancel_contract(client, tenant_headers, contract_dependencies):
    create = client.post("/api/contracts/", json=_payload(contract_dependencies), headers=tenant_headers())
    contract_id = create.get_json()["id"]

    cancel_resp = client.delete(
        f"/api/contracts/{contract_id}",
        json={"reason": "Solicitação"},
        headers=tenant_headers(),
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.get_json()["status"] == "cancelled"
