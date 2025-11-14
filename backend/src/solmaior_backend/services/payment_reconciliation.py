"""Payment reconciliation service with simulated gateway logic."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Iterable

try:  # pragma: no cover - optional dependency shim
    import structlog  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    structlog = None  # type: ignore
    import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from solmaior_backend.db.models.core import Payment
from solmaior_backend.extensions import db
from solmaior_backend.observability.metrics import (
    record_payment_reconciliation,
    record_payment_reconciliation_summary,
)


@dataclass(slots=True)
class ReconciliationOutcome:
    """Internal representation of a reconciliation decision."""

    payment: Payment
    result: str  # paid | failed | skipped
    previous_status: str


class PaymentsReconciliationService:
    """Reconcilia pagamentos pendentes com gateways Asaas/Stripe (simulado)."""

    SUPPORTED_GATEWAYS: tuple[str, ...] = ("asaas", "stripe")
    RECONCILABLE_STATUSES: tuple[str, ...] = ("pending", "processing", "overdue")

    def __init__(self, session: Session | None = None) -> None:
        self.session: Session = session or db.session
        if structlog is not None:  # pragma: no cover - depends on optional dep
            self.logger = structlog.get_logger("payments.reconciliation")
        else:  # pragma: no cover
            self.logger = logging.getLogger("payments.reconciliation")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def reconcile_pending_payments(self, dry_run: bool = False) -> dict[str, Any]:
        candidates = list(self._load_candidates())
        outcomes: list[ReconciliationOutcome] = []

        for payment in candidates:
            previous_status = payment.status
            decision = self._decide_status(payment)

            if decision == "paid":
                if not dry_run:
                    self._mark_paid(payment)
                    record_payment_reconciliation(payment.gateway or "unknown", "paid")
            elif decision == "failed":
                if not dry_run:
                    self._mark_failed(payment)
                    record_payment_reconciliation(payment.gateway or "unknown", "failed")

            outcomes.append(ReconciliationOutcome(
                payment=payment, 
                result=decision,
                previous_status=previous_status
            ))

        if outcomes and not dry_run:
            self.session.flush()
            self.session.commit()

        summary = self._build_summary(outcomes, len(candidates))
        
        # Add detailed information
        summary["details"] = [
            {
                "payment_id": str(outcome.payment.id),
                "gateway": outcome.payment.gateway,
                "result": outcome.result,
                "previous_status": outcome.previous_status,
                "new_status": outcome.result if outcome.result in ["paid", "failed"] else None,
            }
            for outcome in outcomes
        ]
        
        if not dry_run:
            record_payment_reconciliation_summary(
                total_candidates=summary["total_candidates"],
                processed=sum(summary["updated"].values()),
                skipped=summary["skipped"],
            )

        self.logger.info(
            "payments.reconciliation.completed",
            total_candidates=summary["total_candidates"],
            processed=summary["updated"],
            skipped=summary["skipped"],
            dry_run=dry_run,
        )
        return summary

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load_candidates(self) -> Iterable[Payment]:
        stmt = (
            select(Payment)
            .where(
                Payment.gateway.in_(self.SUPPORTED_GATEWAYS),
                Payment.status.in_(self.RECONCILABLE_STATUSES),
            )
            .order_by(Payment.updated_at.asc())
        )
        return self.session.scalars(stmt)

    def _decide_status(self, payment: Payment) -> str:
        notes = (payment.notes or "").lower()
        transaction = (payment.gateway_transaction_id or "").lower()

        if "[simulate=paid]" in notes:
            return "paid"
        if "[simulate=failed]" in notes:
            return "failed"

        if transaction.endswith("-fail") or transaction.endswith("_fail") or "fail" in transaction:
            return "failed"
        if transaction.endswith("-paid") or transaction.endswith("_paid") or "paid" in transaction:
            return "paid"

        if payment.gateway == "asaas":
            if payment.due_date and payment.due_date <= date.today():
                return "paid"
        elif payment.gateway == "stripe":
            effective = self._calculate_effective_amount(payment)
            total_paid = payment.total_paid or Decimal("0.00")
            if total_paid >= effective and effective > Decimal("0.00"):
                return "paid"

        return "skipped"

    def _mark_paid(self, payment: Payment) -> None:
        payment.status = "paid"
        payment.total_paid = self._calculate_effective_amount(payment)
        if payment.total_paid < Decimal("0.00"):
            payment.total_paid = Decimal("0.00")
        payment.paid_at = datetime.now(UTC)
        payment.notes = self._append_note(payment.notes, "Conciliação automática: pagamento confirmado")

    def _mark_failed(self, payment: Payment) -> None:
        payment.status = "failed"
        payment.total_paid = Decimal("0.00")
        payment.paid_at = None
        payment.notes = self._append_note(payment.notes, "Conciliação automática: pagamento falhou")

    @staticmethod
    def _append_note(existing: str | None, note: str) -> str:
        if not existing:
            return note
        if note in existing:
            return existing
        return f"{existing}\n{note}"

    @staticmethod
    def _calculate_effective_amount(payment: Payment) -> Decimal:
        amount = payment.amount or Decimal("0.00")
        discount = payment.discount_amount or Decimal("0.00")
        interest = payment.interest_amount or Decimal("0.00")
        penalty = payment.penalty_amount or Decimal("0.00")
        total = amount - discount + interest + penalty
        return total if total > Decimal("0.00") else Decimal("0.00")

    @staticmethod
    def _build_summary(outcomes: list[ReconciliationOutcome], total_candidates: int) -> dict[str, Any]:
        updated_counts: dict[str, int] = defaultdict(int)
        details: list[dict[str, str]] = []
        skipped = 0

        for outcome in outcomes:
            if outcome.result in {"paid", "failed"}:
                updated_counts[outcome.result] += 1
                details.append(
                    {
                        "payment_id": str(outcome.payment.id),
                        "gateway": outcome.payment.gateway or "unknown",
                        "result": outcome.result,
                    }
                )
            else:
                skipped += 1

        return {
            "total_candidates": total_candidates,
            "updated": {
                "paid": updated_counts.get("paid", 0),
                "failed": updated_counts.get("failed", 0),
            },
            "skipped": skipped,
            "details": details,
        }
