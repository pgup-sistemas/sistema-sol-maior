"""Service layer for StudentGuardian association operations."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Iterable

from sqlalchemy import select

from solmaior_backend.db.models.core import Guardian, Student, StudentGuardian

from .base import TenantService
from .exceptions import NotFoundError, ValidationError
from .guardians import GuardiansService
from .students import StudentsService


class StudentGuardiansService(TenantService):
    """Handle association rules between students and guardians."""

    def list_links(self, *, student_id: uuid.UUID | str | None = None) -> Iterable[StudentGuardian]:
        school_id = self._current_school_id()
        stmt = select(StudentGuardian).where(
            StudentGuardian.guardian.has(Guardian.school_id == school_id)
        )
        if student_id is not None:
            student_uuid = self._normalize_uuid(student_id, "student_id")
            stmt = stmt.where(StudentGuardian.student_id == student_uuid)
        return list(self.session.scalars(stmt))

    def get_link(self, link_id: uuid.UUID | str) -> StudentGuardian:
        link = self._load_link(link_id)
        if not link:
            raise NotFoundError("Vínculo estudante-responsável não encontrado")
        return link

    def create_link(self, data: Dict[str, Any]) -> StudentGuardian:
        student, guardian = self._resolve_entities(data)

        existing_stmt = select(StudentGuardian.id).where(
            StudentGuardian.student_id == student.id,
            StudentGuardian.guardian_id == guardian.id,
        )
        if self.session.scalar(existing_stmt):
            raise ValidationError("Este responsável já está vinculado ao aluno")

        flags = self._extract_flags(data)
        self._enforce_single_flags(student.id, flags)

        link = StudentGuardian(
            student_id=student.id,
            guardian_id=guardian.id,
            **flags,
        )
        self.session.add(link)
        self.session.flush()
        return link

    def update_link(self, link_id: uuid.UUID | str, data: Dict[str, Any]) -> StudentGuardian:
        link = self.get_link(link_id)
        flags = self._extract_flags(data, allow_partial=True)
        if not flags:
            return link

        self._enforce_single_flags(link.student_id, flags, exclude_link_id=link.id)

        for field, value in flags.items():
            setattr(link, field, value)

        self.session.flush()
        self._ensure_student_has_required_flags(link.student_id)
        return link

    def delete_link(self, link_id: uuid.UUID | str) -> None:
        link = self.get_link(link_id)
        if not link:
            return
        student_id = link.student_id

        self.session.delete(link)
        self.session.flush()

        self._ensure_student_has_links(student_id)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load_link(self, link_id: uuid.UUID | str) -> StudentGuardian | None:
        link_uuid = self._normalize_uuid(link_id, "link_id")
        school_id = self._current_school_id()
        stmt = select(StudentGuardian).where(
            StudentGuardian.id == link_uuid,
            StudentGuardian.guardian.has(Guardian.school_id == school_id),
        )
        return self.session.scalar(stmt)

    def _resolve_entities(self, data: Dict[str, Any]) -> tuple[Student, Guardian]:
        student_id = data.get("student_id")
        guardian_id = data.get("guardian_id")
        if not student_id or not guardian_id:
            raise ValidationError("student_id e guardian_id são obrigatórios")

        student_service = StudentsService(session=self.session)
        guardian_service = GuardiansService(session=self.session)

        student = student_service.get_student(student_id)
        guardian = guardian_service.get_guardian(guardian_id)

        if student.school_id != guardian.school_id:
            raise ValidationError("Responsável e aluno devem pertencer à mesma escola")

        return student, guardian

    @staticmethod
    def _extract_flags(data: Dict[str, Any], *, allow_partial: bool = False) -> Dict[str, bool]:
        flags: Dict[str, bool] = {}
        for field in ["is_primary", "is_financial_responsible", "can_authorize_medical"]:
            if field in data:
                flags[field] = bool(data[field])
            elif not allow_partial:
                flags[field] = False
        return flags

    def _enforce_single_flags(
        self,
        student_id: uuid.UUID,
        flags: Dict[str, bool],
        *,
        exclude_link_id: uuid.UUID | None = None,
    ) -> None:
        for field in ["is_primary", "is_financial_responsible"]:
            if flags.get(field):
                stmt = select(StudentGuardian).where(
                    StudentGuardian.student_id == student_id,
                    getattr(StudentGuardian, field).is_(True),
                )
                if exclude_link_id:
                    stmt = stmt.where(StudentGuardian.id != exclude_link_id)
                existing = self.session.scalar(stmt)
                if existing:
                    raise ValidationError(
                        f"O aluno já possui um responsável marcado como {field.replace('_', ' ')}"
                    )

    def _ensure_student_has_required_flags(self, student_id: uuid.UUID) -> None:
        # Ensure at least one financial responsible remains
        stmt = select(StudentGuardian).where(
            StudentGuardian.student_id == student_id,
            StudentGuardian.is_financial_responsible.is_(True),
        )
        if not self.session.scalar(stmt):
            raise ValidationError(
                "O aluno deve possuir ao menos um responsável financeiro"
            )

    def _ensure_student_has_links(self, student_id: uuid.UUID) -> None:
        stmt = select(StudentGuardian.id).where(StudentGuardian.student_id == student_id)
        if not self.session.scalar(stmt):
            raise ValidationError("O aluno deve permanecer com ao menos um responsável vinculado")
        self._ensure_student_has_required_flags(student_id)
