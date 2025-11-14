"""Service layer for contract management and digital signatures."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Iterable, Optional

from sqlalchemy import and_, select

from solmaior_backend.db.models.core import Contract

from .base import TenantService
from .exceptions import NotFoundError, ValidationError

CONTRACT_STATUS_FLOW = {
    "draft": {"draft", "pending_signature", "cancelled"},
    "pending_signature": {"pending_signature", "signed", "cancelled"},
    "signed": {"signed", "active", "cancelled", "expired"},
    "active": {"active", "cancelled", "expired"},
    "expired": {"expired"},
    "cancelled": {"cancelled"},
}

VALID_STATUSES = set(CONTRACT_STATUS_FLOW.keys())


class ContractService(TenantService):
    """Manage contracts with multi-tenant isolation."""

    def list_contracts(
        self,
        *,
        status: Iterable[str] | None = None,
        student_id: uuid.UUID | str | None = None,
        course_id: uuid.UUID | str | None = None,
    ) -> list[Contract]:
        school_id = self._current_school_id()
        stmt = select(Contract).where(Contract.school_id == school_id)

        filters = []
        if status:
            normalized = [self._normalize_status(value) for value in status]
            filters.append(Contract.status.in_(tuple(normalized)))
        if student_id is not None:
            filters.append(Contract.student_id == self._normalize_uuid(student_id, "student_id"))
        if course_id is not None:
            filters.append(Contract.course_id == self._normalize_uuid(course_id, "course_id"))

        if filters:
            stmt = stmt.where(and_(*filters))

        stmt = stmt.order_by(Contract.created_at.desc())
        return list(self.session.scalars(stmt))

    def get_contract(self, contract_id: uuid.UUID | str) -> Contract:
        contract = self._load_contract(contract_id)
        if contract is None:
            raise NotFoundError("Contrato não encontrado")
        return contract

    def create_contract(self, payload: dict) -> Contract:
        status = self._normalize_status(payload.get("status", "draft"))
        start_date = payload.get("start_date")
        end_date = payload.get("end_date")
        if start_date and end_date and end_date <= start_date:
            raise ValidationError("end_date deve ser maior que start_date")

        contract = Contract(
            school_id=self._current_school_id(),
            student_id=self._normalize_uuid(payload["student_id"], "student_id"),
            course_id=self._normalize_uuid(payload["course_id"], "course_id"),
            guardian_id=self._optional_uuid(payload.get("guardian_id"), "guardian_id"),
            contract_number=payload.get("contract_number"),
            start_date=start_date,
            end_date=end_date,
            monthly_amount=payload.get("monthly_amount"),
            enrollment_fee=payload.get("enrollment_fee"),
            material_fee=payload.get("material_fee"),
            discount_percentage=payload.get("discount_percentage"),
            discount_reason=payload.get("discount_reason"),
            payment_day=payload.get("payment_day", 5),
            pdf_document_url=payload.get("pdf_document_url"),
            notes=payload.get("notes"),
            status=status,
        )

        self.session.add(contract)
        self.session.flush()
        return contract

    def update_contract(self, contract_id: uuid.UUID | str, payload: dict) -> Contract:
        contract = self.get_contract(contract_id)

        if "guardian_id" in payload:
            contract.guardian_id = self._optional_uuid(payload.get("guardian_id"), "guardian_id")
        if "contract_number" in payload:
            contract.contract_number = payload.get("contract_number")
        if "start_date" in payload:
            contract.start_date = payload["start_date"]
        if "end_date" in payload:
            new_end = payload["end_date"]
            if contract.start_date and new_end <= contract.start_date:
                raise ValidationError("end_date deve ser maior que start_date")
            contract.end_date = new_end
        if "monthly_amount" in payload:
            contract.monthly_amount = payload["monthly_amount"]
        if "enrollment_fee" in payload:
            contract.enrollment_fee = payload["enrollment_fee"]
        if "material_fee" in payload:
            contract.material_fee = payload["material_fee"]
        if "discount_percentage" in payload:
            contract.discount_percentage = payload["discount_percentage"]
        if "discount_reason" in payload:
            contract.discount_reason = payload["discount_reason"]
        if "payment_day" in payload:
            contract.payment_day = payload["payment_day"]
        if "pdf_document_url" in payload:
            contract.pdf_document_url = payload["pdf_document_url"]
        if "notes" in payload:
            contract.notes = payload["notes"]
        if "status" in payload:
            self._validate_status_transition(contract.status, payload["status"])
            contract.status = self._normalize_status(payload["status"])

        self.session.flush()
        return contract

    def sign_contract(
        self,
        contract_id: uuid.UUID | str,
        *,
        signed_by: uuid.UUID | str,
        ip_address: Optional[str] = None,
        signed_pdf_url: Optional[str] = None,
    ) -> Contract:
        contract = self.get_contract(contract_id)
        if contract.status in {"cancelled", "expired"}:
            raise ValidationError("Contrato não pode ser assinado nesse status")

        signer_id = self._normalize_uuid(signed_by, "signed_by")
        contract.signed_by_id = signer_id
        contract.signed_at = datetime.now(timezone.utc)
        contract.ip_address = ip_address
        if signed_pdf_url:
            contract.signed_pdf_url = signed_pdf_url
        contract.status = "signed"
        self.session.flush()
        return contract

    def cancel_contract(self, contract_id: uuid.UUID | str, *, reason: Optional[str] = None) -> Contract:
        contract = self.get_contract(contract_id)
        if contract.status == "cancelled":
            return contract
        if contract.status == "expired":
            raise ValidationError("Contrato expirado não pode ser cancelado")

        contract.status = "cancelled"
        if reason:
            contract.notes = (contract.notes or "") + f"\nCancelamento: {reason}"
        self.session.flush()
        return contract

    def generate_pdf_stub(self, contract_id: uuid.UUID | str) -> str:
        contract = self.get_contract(contract_id)
        if contract.pdf_document_url:
            return contract.pdf_document_url
        stub_url = f"https://files.solmaior.app/contracts/{contract.id}.pdf"
        contract.pdf_document_url = stub_url
        self.session.flush()
        return stub_url

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _load_contract(self, contract_id: uuid.UUID | str) -> Contract | None:
        stmt = select(Contract).where(
            Contract.id == self._normalize_uuid(contract_id, "contract_id"),
            Contract.school_id == self._current_school_id(),
        )
        return self.session.scalar(stmt)

    def _optional_uuid(self, value: uuid.UUID | str | None, name: str) -> uuid.UUID | None:
        if value is None:
            return None
        return self._normalize_uuid(value, name)

    @staticmethod
    def _normalize_status(raw: str) -> str:
        value = (raw or "").lower()
        if value not in VALID_STATUSES:
            raise ValidationError("Status de contrato inválido")
        return value

    @staticmethod
    def _validate_status_transition(current: str, new_status: str) -> None:
        normalized_new = ContractService._normalize_status(new_status)
        allowed = CONTRACT_STATUS_FLOW.get(current, {current})
        if normalized_new not in allowed:
            raise ValidationError("Transição de status inválida")
