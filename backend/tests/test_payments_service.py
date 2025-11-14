"""Unit tests for PaymentService."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from solmaior_backend.db.models.core import Student
from solmaior_backend.extensions import db
from solmaior_backend.services.exceptions import ValidationError
from solmaior_backend.services.payments import PaymentService


@pytest.fixture
def payment_service(tenant_context):
    return PaymentService()


@pytest.fixture
def student(school):
    record = Student(
        school_id=school.id,
        name="Aluno Pagamento",
        date_of_birth=date(2012, 5, 1),
        status="active",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def base_payload(student):
    return {
        "student_id": student.id,
        "amount": Decimal("250.00"),
        "due_date": date.today() + timedelta(days=10),
        "payment_method": "boleto",
        "status": "pending",
        "installment_number": 1,
        "total_installments": 1,
        "discount_amount": Decimal("0.00"),
        "interest_amount": Decimal("0.00"),
        "penalty_amount": Decimal("0.00"),
        "notes": "Parcela de teste",
    }


def test_create_and_get_payment(payment_service, base_payload):
    payment = payment_service.create_payment(base_payload)

    fetched = payment_service.get_payment(payment.id)
    assert fetched.id == payment.id
    assert fetched.amount == Decimal("250.00")
    assert fetched.status == "pending"


def test_list_payments_filters(payment_service, base_payload):
    payment_service.create_payment(base_payload)
    second = payment_service.create_payment(
        base_payload | {
            "due_date": date.today() + timedelta(days=20),
            "payment_method": "pix",
        }
    )
    payment_service.update_payment(second.id, {"status": "processing"})

    results = payment_service.list_payments(status=["processing"], payment_method="pix")
    assert len(results) == 1
    assert results[0].id == second.id


def test_update_payment_status_validation(payment_service, base_payload):
    payment = payment_service.create_payment(base_payload)

    with pytest.raises(ValidationError):
        payment_service.update_payment(payment.id, {"status": "paid"})

    updated = payment_service.update_payment(payment.id, {"status": "processing"})
    assert updated.status == "processing"


def test_process_payment_to_paid(payment_service, base_payload):
    payment = payment_service.create_payment(base_payload)

    processed = payment_service.process_payment(
        payment.id,
        {"status": "paid", "total_paid": Decimal("250.00"), "notes": "Pagamento confirmado"},
    )

    assert processed.status == "paid"
    assert processed.total_paid == Decimal("250.00")
    assert processed.paid_at is not None


def test_process_payment_to_failed(payment_service, base_payload):
    payment = payment_service.create_payment(base_payload)

    processed = payment_service.process_payment(payment.id, {"status": "failed", "notes": "Falha"})

    assert processed.status == "failed"
    assert processed.total_paid == Decimal("0.00")
    assert processed.paid_at is None


def test_refund_payment_full(payment_service, base_payload):
    payment = payment_service.create_payment(base_payload)
    payment_service.process_payment(
        payment.id,
        {"status": "paid", "total_paid": Decimal("250.00")},
    )

    refunded = payment_service.refund_payment(
        payment.id,
        {"refund_amount": Decimal("250.00"), "reason": "Solicitação do aluno"},
    )

    assert refunded.status == "refunded"
    assert refunded.total_paid == Decimal("0.00")
    assert refunded.paid_at is None


def test_refund_payment_invalid_amount(payment_service, base_payload):
    payment = payment_service.create_payment(base_payload)
    payment_service.process_payment(
        payment.id,
        {"status": "paid", "total_paid": Decimal("100.00")},
    )

    with pytest.raises(ValidationError):
        payment_service.refund_payment(
            payment.id,
            {"refund_amount": Decimal("150.00"), "reason": "Acima do pago"},
        )


def test_bulk_generate_payments(payment_service, base_payload, student):
    created = payment_service.bulk_generate(
        {
            "student_id": student.id,
            "items": [
                {
                    "amount": Decimal("150.00"),
                    "due_date": date.today() + timedelta(days=30),
                    "payment_method": "boleto",
                    "installment_number": 1,
                    "total_installments": 2,
                },
                {
                    "amount": Decimal("150.00"),
                    "due_date": date.today() + timedelta(days=60),
                    "payment_method": "boleto",
                    "installment_number": 2,
                    "total_installments": 2,
                },
            ],
        }
    )

    assert len(created) == 2
    assert all(item.status == "pending" for item in created)


def test_list_overdue_payments(payment_service, base_payload):
    overdue_payload = base_payload | {"due_date": date.today() - timedelta(days=5)}
    payment_service.create_payment(overdue_payload)
    payment_service.create_payment(base_payload)

    payments, total_amount, count = payment_service.list_overdue_payments()

    assert count == 1
    assert total_amount == Decimal("250.00")
    assert payments[0].status == "overdue"
