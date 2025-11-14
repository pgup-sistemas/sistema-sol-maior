"""Service layer for Guardian entity operations."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Iterable

from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from solmaior_backend.db.models.core import Guardian, Student, StudentGuardian

from .base import TenantService
from .exceptions import NotFoundError, ValidationError
from . import validators


class GuardiansService(TenantService):
    """Encapsulates business rules for guardians within a tenant."""

    DEFAULT_PAGE_SIZE = 20

    def list_guardians(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int | None = None,
    ) -> Dict[str, Any]:
        school_id = self._current_school_id()
        page_size = page_size or self.DEFAULT_PAGE_SIZE
        page = max(page, 1)

        filters: list[Any] = [Guardian.school_id == school_id]
        if search:
            normalized = search.strip().lower()
            cpf_digits = validators.normalize_digits(search)
            like_pattern = f"%{normalized}%"
            or_terms = [
                func.lower(Guardian.name).like(like_pattern),
                func.lower(Guardian.email).like(like_pattern),
                func.lower(Guardian.relationship).like(like_pattern),
            ]
            if cpf_digits:
                or_terms.append(Guardian.cpf.ilike(f"%{cpf_digits}%"))
            filters.append(or_(*or_terms))

        stmt = (
            select(Guardian)
            .options(selectinload(Guardian.student_links))
            .where(*filters)
            .order_by(Guardian.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        count_stmt = select(func.count(Guardian.id)).where(*filters)

        items = list(self.session.scalars(stmt))
        total = self.session.scalar(count_stmt) or 0

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def get_guardian(self, guardian_id: uuid.UUID | str) -> Guardian:
        guardian = self._load_guardian(guardian_id)
        if not guardian:
            raise NotFoundError("Responsável não encontrado")
        return guardian

    def create_guardian(self, data: Dict[str, Any]) -> Guardian:
        school_id = self._current_school_id()
        payload = self._prepare_payload(data)
        payload["school_id"] = school_id

        self._ensure_unique_constraints(payload, guardian_id=None)

        guardian = Guardian(**payload)
        self.session.add(guardian)
        self.session.flush()
        return guardian

    def update_guardian(self, guardian_id: uuid.UUID | str, data: Dict[str, Any]) -> Guardian:
        guardian = self.get_guardian(guardian_id)
        payload = self._prepare_payload(data, partial=True)

        self._ensure_unique_constraints(payload, guardian_id=guardian.id)

        for field, value in payload.items():
            setattr(guardian, field, value)

        self.session.flush()
        return guardian

    def delete_guardian(self, guardian_id: uuid.UUID | str) -> None:
        guardian = self.get_guardian(guardian_id)

        # Validate business rule: avoid leaving students without financial responsible
        links = list(guardian.student_links)
        for link in links:
            student = self.session.get(Student, link.student_id)
            if not student or student.school_id != guardian.school_id:
                continue

            if link.is_financial_responsible:
                remaining_financial = self.session.scalar(
                    select(func.count())
                    .select_from(StudentGuardian)
                    .where(
                        StudentGuardian.student_id == link.student_id,
                        StudentGuardian.id != link.id,
                        StudentGuardian.is_financial_responsible.is_(True),
                    )
                )
                if not remaining_financial:
                    raise ValidationError(
                        "Não é possível remover este responsável sem atribuir outro responsável financeiro ao aluno."
                    )

            remaining_links = self.session.scalar(
                select(func.count())
                .select_from(StudentGuardian)
                .where(
                    StudentGuardian.student_id == link.student_id,
                    StudentGuardian.id != link.id,
                )
            )
            if not remaining_links:
                raise ValidationError(
                    "Não é possível remover o último responsável vinculado a um aluno."
                )

        self.session.delete(guardian)
        self.session.flush()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load_guardian(self, guardian_id: uuid.UUID | str) -> Guardian | None:
        guardian_uuid = self._normalize_uuid(guardian_id, "guardian_id")
        school_id = self._current_school_id()
        stmt = (
            select(Guardian)
            .options(selectinload(Guardian.student_links))
            .where(Guardian.id == guardian_uuid, Guardian.school_id == school_id)
        )
        return self.session.scalar(stmt)

    def _prepare_payload(self, data: Dict[str, Any], *, partial: bool = False) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}

        if not partial or "name" in data:
            payload["name"] = validators.validate_required(data.get("name"), "name").strip()

        if not partial or "relationship" in data:
            relationship = validators.validate_required(data.get("relationship"), "relationship").lower()
            allowed = set(Guardian.relationship.property.columns[0].type.enums)
            if relationship not in allowed:
                raise ValidationError("Relacionamento inválido para responsável")
            payload["relationship"] = relationship

        if "cpf" in data or not partial:
            payload["cpf"] = validators.validate_cpf(data.get("cpf"))

        if "phone" in data or not partial:
            payload["phone"] = validators.validate_phone(data.get("phone"), "phone")

        if "phone_secondary" in data or not partial:
            payload["phone_secondary"] = validators.validate_phone(data.get("phone_secondary"), "phone_secondary")

        if "email" in data or not partial:
            payload["email"] = validators.validate_email(data.get("email"))

        if "zip_code" in data or not partial:
            payload["zip_code"] = validators.validate_zip_code(data.get("zip_code"))

        address_fields = ["rg", "address", "city", "state"]
        for field in address_fields:
            if field in data or not partial:
                value = data.get(field)
                payload[field] = value.strip() if isinstance(value, str) else value

        for boolean_field in ["authorized_pickup", "emergency_contact"]:
            if boolean_field in data:
                payload[boolean_field] = bool(data[boolean_field])

        return payload

    def _ensure_unique_constraints(self, payload: Dict[str, Any], guardian_id: uuid.UUID | None) -> None:
        school_id = self._current_school_id()

        if payload.get("cpf"):
            stmt = select(Guardian.id).where(
                Guardian.school_id == school_id,
                Guardian.cpf == payload["cpf"],
            )
            if guardian_id:
                stmt = stmt.where(Guardian.id != guardian_id)
            exists = self.session.scalar(stmt)
            if exists:
                raise ValidationError("CPF já cadastrado para outro responsável nesta escola")

        if payload.get("email"):
            stmt = select(Guardian.id).where(
                Guardian.school_id == school_id,
                func.lower(Guardian.email) == func.lower(payload["email"]),
            )
            if guardian_id:
                stmt = stmt.where(Guardian.id != guardian_id)
            if self.session.scalar(stmt):
                raise ValidationError("Email já cadastrado para outro responsável nesta escola")

    def preload_guardians(self, guardian_ids: Iterable[uuid.UUID]) -> Dict[uuid.UUID, Guardian]:
        school_id = self._current_school_id()
        stmt = select(Guardian).where(
            Guardian.school_id == school_id,
            Guardian.id.in_(list(guardian_ids)),
        )
        return {guardian.id: guardian for guardian in self.session.scalars(stmt)}
