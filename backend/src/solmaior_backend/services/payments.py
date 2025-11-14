"""Service layer for payment management operations."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, UTC
from decimal import Decimal
from typing import Iterable, Sequence, Optional, List, Dict, Tuple

from sqlalchemy import and_, select, func, or_, desc
from sqlalchemy.orm import Session

from solmaior_backend.extensions import db
from solmaior_backend.services.base import TenantService
from solmaior_backend.api.schemas.payments import (
    ContractCreate, ContractUpdate, PaymentCreate, PaymentUpdate,
    PaymentSearchRequest
)


class PaymentService(TenantService):
    """Manage payments with tenant isolation and business rules."""

    STATUS_VALUES = {
        "pending",
        "processing",
        "paid",
        "overdue",
        "cancelled",
        "refunded",
        "failed",
    }
    PAYMENT_METHOD_VALUES = {
        "credit_card",
        "boleto",
        "pix",
        "cash",
        "bank_transfer",
        "check",
    }
    PAYMENT_GATEWAY_VALUES = {
        "stripe",
        "asaas",
        "mercadopago",
        "manual",
    }
    PROCESSABLE_STATUSES = {"pending", "processing", "overdue"}
    TERMINAL_STATUSES = {"paid", "cancelled", "refunded", "failed"}
    STATUS_FLOW = {
        "pending": {"pending", "processing", "cancelled", "overdue"},
        "processing": {"processing", "paid", "failed", "cancelled"},
        "overdue": {"overdue", "paid", "failed", "cancelled"},
        "paid": {"paid"},
        "cancelled": {"cancelled"},
        "refunded": {"refunded"},
        "failed": {"failed"},
    }

    def list_payments(
        self,
        *,
        status: Iterable[str] | None = None,
        student_id: uuid.UUID | str | None = None,
        contract_id: uuid.UUID | str | None = None,
        subscription_id: uuid.UUID | str | None = None,
        course_id: uuid.UUID | str | None = None,
        due_date_from: date | None = None,
        due_date_to: date | None = None,
        payment_method: str | None = None,
        gateway: str | None = None,
    ) -> list[Payment]:
        """List payments applying optional filters."""

        school_id = self._current_school_id()
        stmt = select(Payment).where(Payment.school_id == school_id)

        filters = []
        if status:
            normalized = [self._normalize_status(value) for value in status]
            filters.append(Payment.status.in_(tuple(normalized)))
        if student_id is not None:
            filters.append(Payment.student_id == self._normalize_uuid(student_id, "student_id"))
        if contract_id is not None:
            filters.append(Payment.contract_id == self._normalize_uuid(contract_id, "contract_id"))
        if subscription_id is not None:
            filters.append(Payment.subscription_id == self._normalize_uuid(subscription_id, "subscription_id"))
        if course_id is not None:
            filters.append(Payment.course_id == self._normalize_uuid(course_id, "course_id"))
        if due_date_from is not None:
            filters.append(Payment.due_date >= due_date_from)
        if due_date_to is not None:
            filters.append(Payment.due_date <= due_date_to)
        if payment_method is not None:
            filters.append(Payment.payment_method == self._normalize_payment_method(payment_method))
        if gateway is not None:
            filters.append(Payment.gateway == self._normalize_gateway(gateway))

        if filters:
            stmt = stmt.where(and_(*filters))

        stmt = stmt.order_by(Payment.due_date.asc(), Payment.created_at.desc())
        return list(self.session.scalars(stmt))

    def get_payment(self, payment_id: uuid.UUID | str) -> Payment:
        payment = self._load_payment(payment_id)
        if payment is None:
            raise NotFoundError("Pagamento não encontrado")
        return payment

    def create_payment(self, payload: dict) -> Payment:
        """Create a payment enforcing tenant scoping and validation."""

        status = self._normalize_status(payload.get("status", "pending"))
        payment_method = self._normalize_payment_method(payload.get("payment_method", "boleto"))
        gateway = self._optional_gateway(payload.get("gateway"))
        total_paid = Decimal(payload.get("total_paid", Decimal("0.00")))
        paid_at = payload.get("paid_at")

        if total_paid < Decimal("0.00"):
            raise ValidationError("total_paid não pode ser negativo")
        if status == "paid" and total_paid == Decimal("0.00"):
            total_paid = self._default_total_paid(payload)

        payment = Payment(
            school_id=self._current_school_id(),
            student_id=self._normalize_uuid(payload["student_id"], "student_id"),
            contract_id=self._optional_uuid(payload.get("contract_id"), "contract_id"),
            subscription_id=self._optional_uuid(payload.get("subscription_id"), "subscription_id"),
            course_id=self._optional_uuid(payload.get("course_id"), "course_id"),
            amount=payload["amount"],
            due_date=payload["due_date"],
            payment_method=payment_method,
            status=status,
            installment_number=payload.get("installment_number", 1),
            total_installments=payload.get("total_installments", 1),
            discount_amount=payload.get("discount_amount", Decimal("0.00")),
            interest_amount=payload.get("interest_amount", Decimal("0.00")),
            penalty_amount=payload.get("penalty_amount", Decimal("0.00")),
            description=payload.get("description"),
            notes=payload.get("notes"),
            gateway=gateway,
            gateway_payment_url=payload.get("gateway_payment_url"),
            gateway_transaction_id=payload.get("gateway_transaction_id"),
            boleto_code=payload.get("boleto_code"),
            pix_qrcode=payload.get("pix_qrcode"),
            pix_code=payload.get("pix_code"),
            total_paid=total_paid,
            paid_at=paid_at,
            processed_by_id=self._optional_uuid(payload.get("processed_by_id"), "processed_by_id"),
        )

        self.session.add(payment)
        self.session.flush()
        return payment

    def update_payment(self, payment_id: uuid.UUID | str, payload: dict) -> Payment:
        payment = self.get_payment(payment_id)

        if "status" in payload:
            new_status = self._normalize_status(payload["status"])
            self._validate_status_transition(payment.status, new_status)
            payment.status = new_status

        if "student_id" in payload:
            raise ValidationError("student_id não pode ser alterado")

        if "contract_id" in payload:
            payment.contract_id = self._optional_uuid(payload.get("contract_id"), "contract_id")
        if "subscription_id" in payload:
            payment.subscription_id = self._optional_uuid(payload.get("subscription_id"), "subscription_id")
        if "course_id" in payload:
            payment.course_id = self._optional_uuid(payload.get("course_id"), "course_id")
        if "amount" in payload:
            payment.amount = payload["amount"]
        if "due_date" in payload:
            payment.due_date = payload["due_date"]
        if "payment_method" in payload:
            payment.payment_method = self._normalize_payment_method(payload["payment_method"])
        if "installment_number" in payload:
            payment.installment_number = payload["installment_number"]
        if "total_installments" in payload:
            payment.total_installments = payload["total_installments"]
        if "discount_amount" in payload:
            payment.discount_amount = payload["discount_amount"]
        if "interest_amount" in payload:
            payment.interest_amount = payload["interest_amount"]
        if "penalty_amount" in payload:
            payment.penalty_amount = payload["penalty_amount"]
        if "description" in payload:
            payment.description = payload["description"]
        if "notes" in payload:
            payment.notes = payload["notes"]
        if "gateway" in payload:
            payment.gateway = self._optional_gateway(payload.get("gateway"))
        if "gateway_payment_url" in payload:
            payment.gateway_payment_url = payload.get("gateway_payment_url")
        if "gateway_transaction_id" in payload:
            payment.gateway_transaction_id = payload.get("gateway_transaction_id")
        if "boleto_code" in payload:
            payment.boleto_code = payload.get("boleto_code")
        if "pix_qrcode" in payload:
            payment.pix_qrcode = payload.get("pix_qrcode")
        if "pix_code" in payload:
            payment.pix_code = payload.get("pix_code")
        if "paid_at" in payload:
            payment.paid_at = payload.get("paid_at")
        if "total_paid" in payload:
            new_total = payload["total_paid"]
            if new_total is not None and new_total < Decimal("0.00"):
                raise ValidationError("total_paid não pode ser negativo")
            payment.total_paid = new_total or Decimal("0.00")

        self.session.flush()
        return payment

    def process_payment(self, payment_id: uuid.UUID | str, payload: dict) -> Payment:
        payment = self.get_payment(payment_id)

        if payment.status not in self.PROCESSABLE_STATUSES:
            raise ValidationError("Pagamento não pode ser processado neste status")

        new_status = self._normalize_status(payload.get("status", "paid"))
        if new_status not in {"paid", "failed"}:
            raise ValidationError("Status permitido: paid ou failed")

        processed_by_id = self._optional_uuid(payload.get("processed_by_id"), "processed_by_id")
        payment.processed_by_id = processed_by_id

        if "payment_method" in payload and payload["payment_method"] is not None:
            payment.payment_method = self._normalize_payment_method(payload["payment_method"])
        if "gateway" in payload:
            payment.gateway = self._optional_gateway(payload.get("gateway"))
        if "gateway_transaction_id" in payload:
            payment.gateway_transaction_id = payload.get("gateway_transaction_id")
        if "gateway_payment_url" in payload:
            payment.gateway_payment_url = payload.get("gateway_payment_url")
        if "boleto_code" in payload:
            payment.boleto_code = payload.get("boleto_code")
        if "pix_qrcode" in payload:
            payment.pix_qrcode = payload.get("pix_qrcode")
        if "pix_code" in payload:
            payment.pix_code = payload.get("pix_code")
        if "notes" in payload and payload["notes"]:
            payment.notes = (payment.notes or "") + f"\nProcessamento: {payload['notes']}"

        if new_status == "paid":
            total_paid = payload.get("total_paid")
            if total_paid is None:
                total_paid = self._calculate_effective_amount(payment)
            if total_paid < Decimal("0.00"):
                raise ValidationError("total_paid não pode ser negativo")
            payment.total_paid = total_paid
            payment.paid_at = payload.get("paid_at") or datetime.now(UTC)
            payment.status = "paid"
        else:
            payment.total_paid = Decimal("0.00")
            payment.paid_at = None
            payment.status = "failed"

        self.session.flush()
        return payment

    def refund_payment(self, payment_id: uuid.UUID | str, payload: dict) -> Payment:
        payment = self.get_payment(payment_id)

        if payment.status not in {"paid", "refunded"}:
            raise ValidationError("Somente pagamentos pagos podem ser estornados")

        refund_amount = payload["refund_amount"]
        if refund_amount <= Decimal("0.00"):
            raise ValidationError("refund_amount deve ser positivo")

        outstanding = payment.total_paid
        if refund_amount > outstanding:
            raise ValidationError("refund_amount não pode exceder o valor pago")

        processed_by_id = self._optional_uuid(payload.get("processed_by_id"), "processed_by_id")
        payment.processed_by_id = processed_by_id or payment.processed_by_id

        payment.total_paid = outstanding - refund_amount
        if payment.total_paid <= Decimal("0.00"):
            payment.total_paid = Decimal("0.00")
            payment.status = "refunded"
            payment.paid_at = None
        else:
            payment.status = "refunded"

        notes = payload.get("notes")
        reason = payload.get("reason")
        note_entry = "Estorno registrado"
        if reason:
            note_entry += f" - Motivo: {reason}"
        if notes:
            note_entry += f" ({notes})"
        payment.notes = (payment.notes or "") + f"\n{note_entry}"

        self.session.flush()
        return payment

    def bulk_generate(self, payload: dict) -> list[Payment]:
        """Generate multiple payments for a student/contract in a single operation."""

        student_id = self._normalize_uuid(payload["student_id"], "student_id")
        contract_id = self._optional_uuid(payload.get("contract_id"), "contract_id")
        subscription_id = self._optional_uuid(payload.get("subscription_id"), "subscription_id")
        course_id = self._optional_uuid(payload.get("course_id"), "course_id")
        items: Sequence[dict] = payload.get("items", [])

        if not items:
            raise ValidationError("items deve conter pelo menos um pagamento")

        created: list[Payment] = []
        for item in items:
            payment_method = self._normalize_payment_method(item.get("payment_method", "boleto"))
            payment = Payment(
                school_id=self._current_school_id(),
                student_id=student_id,
                contract_id=contract_id,
                subscription_id=subscription_id,
                course_id=course_id,
                amount=item["amount"],
                due_date=item["due_date"],
                payment_method=payment_method,
                status="pending",
                installment_number=item.get("installment_number", 1),
                total_installments=item.get("total_installments", 1),
                discount_amount=item.get("discount_amount", Decimal("0.00")),
                interest_amount=item.get("interest_amount", Decimal("0.00")),
                penalty_amount=item.get("penalty_amount", Decimal("0.00")),
                description=item.get("description"),
                notes=item.get("notes"),
                total_paid=Decimal("0.00"),
            )
            self.session.add(payment)
            created.append(payment)

        self.session.flush()
        return created

    def list_overdue_payments(self) -> tuple[list[Payment], Decimal, int]:
        """Return overdue payments with aggregated outstanding amount."""

        today = date.today()
        school_id = self._current_school_id()

        stmt = select(Payment).where(
            Payment.school_id == school_id,
            Payment.due_date < today,
            Payment.status.in_(tuple(self.PROCESSABLE_STATUSES | {"overdue"})),
        ).order_by(Payment.due_date.asc())

        payments = list(self.session.scalars(stmt))
        for payment in payments:
            if payment.status in {"pending", "processing"}:
                payment.status = "overdue"
        total = sum((self._calculate_outstanding(payment) for payment in payments), Decimal("0.00"))

        self.session.flush()
        return payments, total, len(payments)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _load_payment(self, payment_id: uuid.UUID | str) -> Payment | None:
        stmt = select(Payment).where(
            Payment.id == self._normalize_uuid(payment_id, "payment_id"),
            Payment.school_id == self._current_school_id(),
        )
        return self.session.scalar(stmt)

    def _optional_uuid(self, value: uuid.UUID | str | None, name: str) -> uuid.UUID | None:
        if value is None:
            return None
        return self._normalize_uuid(value, name)

    def _normalize_status(self, raw: str) -> str:
        value = (raw or "").lower()
        if value not in self.STATUS_VALUES:
            raise ValidationError("Status de pagamento inválido")
        return value

    def _normalize_payment_method(self, raw: str) -> str:
        value = (raw or "").lower()
        if value not in self.PAYMENT_METHOD_VALUES:
            raise ValidationError("Método de pagamento inválido")
        return value

    def _normalize_gateway(self, raw: str) -> str:
        value = (raw or "").lower()
        if value not in self.PAYMENT_GATEWAY_VALUES:
            raise ValidationError("Gateway de pagamento inválido")
        return value

    def _optional_gateway(self, value: str | None) -> str | None:
        if value is None:
            return None
        return self._normalize_gateway(value)

    def _validate_status_transition(self, current: str, new_status: str) -> None:
        allowed = self.STATUS_FLOW.get(current, {current})
        if new_status not in allowed:
            raise ValidationError("Transição de status inválida")

    @staticmethod
    def _calculate_effective_amount(payment: Payment) -> Decimal:
        return (
            payment.amount
            - (payment.discount_amount or Decimal("0.00"))
            + (payment.interest_amount or Decimal("0.00"))
            + (payment.penalty_amount or Decimal("0.00"))
        )

    def _calculate_outstanding(self, payment: Payment) -> Decimal:
        effective = self._calculate_effective_amount(payment)
        total_paid = payment.total_paid or Decimal("0.00")
        remaining = effective - total_paid
        return remaining if remaining > Decimal("0.00") else Decimal("0.00")

    def _default_total_paid(self, payload: dict) -> Decimal:
        amount = payload.get("amount", Decimal("0.00"))
        discount = payload.get("discount_amount", Decimal("0.00"))
        interest = payload.get("interest_amount", Decimal("0.00"))
        penalty = payload.get("penalty_amount", Decimal("0.00"))
        effective = amount - discount + interest + penalty
        return effective if effective > Decimal("0.00") else Decimal("0.00")
