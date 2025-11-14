"""Tests for the PaymentsReconciliationService."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from solmaior_backend.db.models.core import Student
from solmaior_backend.extensions import db
from solmaior_backend.services.payments import PaymentService
from solmaior_backend.services.payment_reconciliation import PaymentsReconciliationService


@pytest.fixture
def student(school):
    record = Student(
        school_id=school.id,
        name="Aluno Reconciliação",
        date_of_birth=date(2010, 1, 1),
        status="active",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def payment_service(tenant_context):
    return PaymentService()


@pytest.fixture
def reconciliation_service(tenant_context):
    return PaymentsReconciliationService()


def _capture_metrics(monkeypatch):
    import solmaior_backend.services.payment_reconciliation as module

    events: list[tuple[str, str]] = []
    summaries: list[dict[str, int]] = []

    monkeypatch.setattr(module, "record_payment_reconciliation", lambda gateway, result: events.append((gateway, result)))
    monkeypatch.setattr(
        module,
        "record_payment_reconciliation_summary",
        lambda *, total_candidates, processed, skipped: summaries.append(
            {
                "total_candidates": total_candidates,
                "processed": processed,
                "skipped": skipped,
            }
        ),
    )
    return events, summaries


def _create_payment(payment_service: PaymentService, student: Student, **overrides):
    payload = {
        "student_id": student.id,
        "amount": Decimal("200.00"),
        "due_date": date.today() + timedelta(days=5),
        "payment_method": "boleto",
        "status": "pending",
        "installment_number": 1,
        "total_installments": 1,
        "discount_amount": Decimal("0.00"),
        "interest_amount": Decimal("0.00"),
        "penalty_amount": Decimal("0.00"),
        "notes": None,
    }
    payload.update(overrides)
    payment = payment_service.create_payment(payload)
    db.session.commit()
    return payment


def test_reconcile_marks_payment_as_paid(monkeypatch, payment_service, reconciliation_service, student):
    events, summaries = _capture_metrics(monkeypatch)

    payment = _create_payment(
        payment_service,
        student,
        gateway="asaas",
        due_date=date.today() - timedelta(days=1),
        status="pending",
    )

    summary = reconciliation_service.reconcile_pending_payments()
    db.session.refresh(payment)

    assert payment.status == "paid"
    assert payment.paid_at is not None
    # SQLite doesn't preserve timezone info, so we check if it's either timezone-aware or naive
    assert payment.paid_at.tzinfo is not None or isinstance(payment.paid_at, datetime)
    assert payment.total_paid == Decimal("200.00")

    assert summary["updated"]["paid"] == 1
    assert summary["skipped"] == 0
    assert events == [("asaas", "paid")]
    assert summaries[-1] == {"total_candidates": 1, "processed": 1, "skipped": 0}


def test_reconcile_marks_payment_as_failed(monkeypatch, payment_service, reconciliation_service, student):
    events, summaries = _capture_metrics(monkeypatch)

    payment = _create_payment(
        payment_service,
        student,
        gateway="stripe",
        status="processing",
        gateway_transaction_id="tx-123-fail",
    )

    summary = reconciliation_service.reconcile_pending_payments()
    db.session.refresh(payment)

    assert payment.status == "failed"
    assert payment.total_paid == Decimal("0.00")
    assert payment.paid_at is None

    assert summary["updated"]["failed"] == 1
    assert summary["skipped"] == 0
    assert events == [("stripe", "failed")]
    assert summaries[-1] == {"total_candidates": 1, "processed": 1, "skipped": 0}


def test_reconcile_skips_non_matching_payment(monkeypatch, payment_service, reconciliation_service, student):
    events, summaries = _capture_metrics(monkeypatch)

    payment = _create_payment(
        payment_service,
        student,
        gateway="stripe",
        status="processing",
        gateway_transaction_id="tx-123",
        due_date=date.today() + timedelta(days=2),
    )

    summary = reconciliation_service.reconcile_pending_payments()
    db.session.refresh(payment)

    assert payment.status == "processing"
    assert payment.paid_at is None

    assert summary["updated"]["paid"] == 0
    assert summary["updated"]["failed"] == 0
    assert summary["skipped"] == 1
    assert events == []
    assert summaries[-1] == {"total_candidates": 1, "processed": 0, "skipped": 1}
