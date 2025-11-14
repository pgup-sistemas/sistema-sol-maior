"""Service layer for Student entity operations."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Iterable

from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from solmaior_backend.db.models.core import Guardian, Student, StudentGuardian

from . import validators
from .base import TenantService
from .exceptions import NotFoundError, ValidationError


class StudentsService(TenantService):
    """Encapsulates student-centric business rules within a tenant."""

    DEFAULT_PAGE_SIZE = 20

    def list_students(
        self,
        *,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int | None = None,
    ) -> Dict[str, Any]:
        school_id = self._current_school_id()
        page_size = page_size or self.DEFAULT_PAGE_SIZE
        page = max(page, 1)

        filters: list[Any] = [Student.school_id == school_id]
        if status:
            filters.append(Student.status == status)
        if search:
            normalized = search.strip().lower()
            cpf_digits = validators.normalize_digits(search)
            like_pattern = f"%{normalized}%"
            or_terms = [
                func.lower(Student.name).like(like_pattern),
                func.lower(Student.email).like(like_pattern),
            ]
            if cpf_digits:
                or_terms.append(Student.cpf.ilike(f"%{cpf_digits}%"))
            filters.append(or_(*or_terms))

        stmt = (
            select(Student)
            .options(selectinload(Student.guardian_links))
            .where(*filters)
            .order_by(Student.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        count_stmt = select(func.count(Student.id)).where(*filters)

        items = list(self.session.scalars(stmt))
        total = self.session.scalar(count_stmt) or 0

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def get_student(self, student_id: uuid.UUID | str) -> Student:
        student = self._load_student(student_id)
        if not student:
            raise NotFoundError("Aluno não encontrado")
        return student

    def create_student(self, data: Dict[str, Any]) -> Student:
        school_id = self._current_school_id()
        payload = self._prepare_payload(data)
        payload["school_id"] = school_id

        self._ensure_unique_constraints(payload, student_id=None)

        student = Student(**payload)
        self.session.add(student)
        self.session.flush()
        return student

    def update_student(self, student_id: uuid.UUID | str, data: Dict[str, Any]) -> Student:
        student = self.get_student(student_id)
        payload = self._prepare_payload(data, partial=True)

        self._ensure_unique_constraints(payload, student_id=student.id)

        for field, value in payload.items():
            setattr(student, field, value)

        self.session.flush()
        return student

    def delete_student(self, student_id: uuid.UUID | str) -> None:
        student = self.get_student(student_id)

        if student.guardian_links:
            raise ValidationError("Não é possível remover aluno com responsáveis vinculados")

        self.session.delete(student)
        self.session.flush()

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    def _load_student(self, student_id: uuid.UUID | str) -> Student | None:
        student_uuid = self._normalize_uuid(student_id, "student_id")
        school_id = self._current_school_id()
        stmt = (
            select(Student)
            .options(selectinload(Student.guardian_links))
            .where(Student.id == student_uuid, Student.school_id == school_id)
        )
        return self.session.scalar(stmt)

    def _prepare_payload(self, data: Dict[str, Any], *, partial: bool = False) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}

        if not partial or "name" in data:
            payload["name"] = validators.validate_required(data.get("name"), "name").strip()

        if not partial or "date_of_birth" in data:
            birth_date = validators.validate_required(data.get("date_of_birth"), "date_of_birth")
            validators.validate_birth_date(birth_date)
            payload["date_of_birth"] = birth_date

        if "registration_number" in data or not partial:
            registration = data.get("registration_number")
            payload["registration_number"] = registration.strip() if isinstance(registration, str) else registration

        if "email" in data or not partial:
            payload["email"] = validators.validate_email(data.get("email"))

        if "phone" in data or not partial:
            payload["phone"] = validators.validate_phone(data.get("phone"), "phone")

        if "cpf" in data or not partial:
            payload["cpf"] = validators.validate_cpf(data.get("cpf"))

        for field in ["rg", "address", "city", "state", "zip_code", "photo_url", "medical_info", "allergies", "emergency_contact_name", "emergency_contact_phone", "notes"]:
            if field in data or not partial:
                value = data.get(field)
                if field == "zip_code":
                    payload[field] = validators.validate_zip_code(value)
                elif field in {"emergency_contact_phone"}:
                    payload[field] = validators.validate_phone(value, field)
                else:
                    payload[field] = value.strip() if isinstance(value, str) else value

        if "status" in data or not partial:
            status = data.get("status", Student.status.default.arg if Student.status.default is not None else "active")
            allowed = set(Student.status.property.columns[0].type.enums)
            if status not in allowed:
                raise ValidationError("Status inválido")
            payload["status"] = status

        if "enrollment_date" in data or not partial:
            payload["enrollment_date"] = data.get("enrollment_date")

        if "graduation_date" in data or not partial:
            payload["graduation_date"] = data.get("graduation_date")

        validators.validate_graduation_date(payload.get("enrollment_date"), payload.get("graduation_date"))

        return payload

    def _ensure_unique_constraints(self, payload: Dict[str, Any], student_id: uuid.UUID | None) -> None:
        school_id = self._current_school_id()

        def exists(stmt: Any) -> bool:
            if student_id:
                stmt = stmt.where(Student.id != student_id)
            return bool(self.session.scalar(stmt))

        if payload.get("registration_number"):
            stmt = select(Student.id).where(
                Student.school_id == school_id,
                Student.registration_number == payload["registration_number"],
            )
            if exists(stmt):
                raise ValidationError("Número de matrícula já cadastrado")

        if payload.get("cpf"):
            stmt = select(Student.id).where(
                Student.school_id == school_id,
                Student.cpf == payload["cpf"],
            )
            if exists(stmt):
                raise ValidationError("CPF já cadastrado para outro aluno nesta escola")

        if payload.get("email"):
            stmt = select(Student.id).where(
                Student.school_id == school_id,
                func.lower(Student.email) == func.lower(payload["email"]),
            )
            if exists(stmt):
                raise ValidationError("Email já cadastrado para outro aluno nesta escola")

    def preload_students(self, student_ids: Iterable[uuid.UUID]) -> Dict[uuid.UUID, Student]:
        school_id = self._current_school_id()
        stmt = select(Student).where(
            Student.school_id == school_id,
            Student.id.in_(list(student_ids)),
        )
        return {student.id: student for student in self.session.scalars(stmt)}
