"""Attendance service handling presence records and business rules."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timezone
from typing import Any, Iterable, Optional

from sqlalchemy import and_, select, func, case
from sqlalchemy.orm import joinedload

from solmaior_backend.db.models.core import Attendance, Lesson, LessonStudent, Student

from .base import TenantService
from .exceptions import NotFoundError, ValidationError

ATTENDANCE_STATUSES = {"present", "absent", "justified", "late"}


class AttendanceService(TenantService):
    """Manage presence records for lessons within a tenant scope."""

    def list_attendance(
        self,
        *,
        lesson_id: uuid.UUID | str | None = None,
        student_id: uuid.UUID | str | None = None,
        status: Iterable[str] | None = None,
    ) -> list[Attendance]:
        filters: list = []

        if lesson_id is not None:
            filters.append(Attendance.lesson_id == self._normalize_uuid(lesson_id, "lesson_id"))
        if student_id is not None:
            filters.append(Attendance.student_id == self._normalize_uuid(student_id, "student_id"))
        if status is not None:
            filters.append(Attendance.status.in_(tuple(status)))

        stmt = (
            select(Attendance)
            .options(joinedload(Attendance.lesson), joinedload(Attendance.student))
            .join(Lesson, Attendance.lesson_id == Lesson.id)
            .where(Lesson.school_id == self._current_school_id())
        )
        if filters:
            stmt = stmt.where(and_(*filters))
        stmt = stmt.order_by(Attendance.marked_at.desc())
        return list(self.session.scalars(stmt))

    def get_attendance(self, attendance_id: uuid.UUID | str) -> Attendance:
        record = self._load_attendance(attendance_id)
        if record is None:
            raise NotFoundError("Registro de presença não encontrado")
        return record

    def mark_attendance(self, lesson_id: uuid.UUID | str, payload: dict) -> Attendance:
        lesson = self._load_lesson(lesson_id)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")
        if lesson.status == "cancelled":
            raise ValidationError("Não é possível registrar presença em aula cancelada")

        student_id = self._normalize_uuid(payload.get("student_id"), "student_id")
        self._ensure_student_enrolled(lesson.id, student_id)

        status = (payload.get("status") or "present").lower()
        if status not in ATTENDANCE_STATUSES:
            raise ValidationError("Status de presença inválido")

        arrival_time = payload.get("arrival_time")
        if arrival_time is not None and not isinstance(arrival_time, time):
            raise ValidationError("arrival_time deve ser um horário válido")

        justification = payload.get("justification")
        notes = payload.get("notes")
        marked_by = payload.get("marked_by")
        if marked_by is None:
            raise ValidationError("marked_by é obrigatório")
        marked_by_uuid = self._normalize_uuid(marked_by, "marked_by")

        existing = self._load_attendance_for_lesson(lesson.id, student_id)
        now = datetime.now(timezone.utc)
        if existing:
            self._ensure_mutable(lesson)
            existing.status = status
            existing.arrival_time = arrival_time
            existing.justification = justification
            existing.notes = notes
            existing.marked_by_id = marked_by_uuid
            existing.marked_at = now
            self.session.flush()
            return existing

        record = Attendance(
            lesson_id=lesson.id,
            student_id=student_id,
            status=status,
            arrival_time=arrival_time,
            justification=justification,
            notes=notes,
            marked_by_id=marked_by_uuid,
            marked_at=now,
        )
        self.session.add(record)
        self.session.flush()
        return record

    def attendance_report(
        self,
        *,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        group_by: Iterable[str] | None = None,
        teacher_id: uuid.UUID | str | None = None,
        course_id: uuid.UUID | str | None = None,
        student_id: uuid.UUID | str | None = None,
        status: Iterable[str] | None = None,
    ) -> list[dict]:
        valid_groups = {"teacher", "course", "student", "status", "date"}
        requested_groups = group_by or ["teacher", "course", "status"]

        resolved_groups: list[str] = []
        for item in requested_groups:
            if item not in valid_groups:
                raise ValidationError("Parâmetro group_by inválido")
            if item not in resolved_groups:
                resolved_groups.append(item)

        group_columns: list = []
        labeled_columns: list[tuple[str, Any]] = []

        def add_group(label: str, column):
            group_columns.append(column)
            labeled_columns.append((label, column.label(label)))

        if "teacher" in resolved_groups:
            add_group("teacher_id", Lesson.teacher_id)
        if "course" in resolved_groups:
            add_group("course_id", Lesson.course_id)
        if "student" in resolved_groups:
            add_group("student_id", Attendance.student_id)
        if "status" in resolved_groups:
            add_group("status", Attendance.status)
        if "date" in resolved_groups:
            add_group("lesson_date", Lesson.date)

        school_id = self._current_school_id()

        total_expr = func.count(Attendance.id).label("total")
        present_expr = func.coalesce(func.sum(case((Attendance.status == "present", 1), else_=0)), 0).label("present")
        absent_expr = func.coalesce(func.sum(case((Attendance.status == "absent", 1), else_=0)), 0).label("absent")
        justified_expr = func.coalesce(func.sum(case((Attendance.status == "justified", 1), else_=0)), 0).label("justified")
        late_expr = func.coalesce(func.sum(case((Attendance.status == "late", 1), else_=0)), 0).label("late")

        select_columns = [col for _, col in labeled_columns]
        stmt = select(*select_columns, total_expr, present_expr, absent_expr, justified_expr, late_expr)
        stmt = stmt.select_from(Attendance).join(Lesson, Attendance.lesson_id == Lesson.id)
        stmt = stmt.where(Lesson.school_id == school_id)

        if start_date is not None and end_date is not None and end_date < start_date:
            raise ValidationError("end_date deve ser igual ou posterior a start_date")

        if start_date is not None:
            stmt = stmt.where(Lesson.date >= start_date)
        if end_date is not None:
            stmt = stmt.where(Lesson.date <= end_date)
        if teacher_id is not None:
            stmt = stmt.where(Lesson.teacher_id == self._normalize_uuid(teacher_id, "teacher_id"))
        if course_id is not None:
            stmt = stmt.where(Lesson.course_id == self._normalize_uuid(course_id, "course_id"))
        if student_id is not None:
            stmt = stmt.where(Attendance.student_id == self._normalize_uuid(student_id, "student_id"))
        if status is not None:
            normalized_status: list[str] = []
            for item in status:
                item_lower = item.lower()
                if item_lower not in ATTENDANCE_STATUSES:
                    raise ValidationError("Status de presença inválido")
                normalized_status.append(item_lower)
            stmt = stmt.where(Attendance.status.in_(tuple(normalized_status)))

        if group_columns:
            stmt = stmt.group_by(*group_columns)

        results: list[dict] = []
        result_rows = self.session.execute(stmt).mappings()
        for row in result_rows:
            group_data = {label: row.get(label) for label, _ in labeled_columns}
            totals = {
                "total": row["total"],
                "present": row["present"],
                "absent": row["absent"],
                "justified": row["justified"],
                "late": row["late"],
            }
            results.append({"group": group_data, "totals": totals})
        return results

    def update_attendance(self, attendance_id: uuid.UUID | str, payload: dict) -> Attendance:
        record = self._load_attendance(attendance_id, load_relations=True)
        if record is None:
            raise NotFoundError("Registro de presença não encontrado")

        lesson = record.lesson
        self._ensure_mutable(lesson)

        if "status" in payload:
            new_status = payload["status"].lower()
            if new_status not in ATTENDANCE_STATUSES:
                raise ValidationError("Status de presença inválido")
            record.status = new_status

        if "arrival_time" in payload:
            arrival_time = payload["arrival_time"]
            if arrival_time is not None and not isinstance(arrival_time, time):
                raise ValidationError("arrival_time deve ser um horário válido")
            record.arrival_time = arrival_time

        if "justification" in payload:
            record.justification = payload["justification"]
        if "notes" in payload:
            record.notes = payload["notes"]

        if "marked_by" in payload:
            record.marked_by_id = self._normalize_uuid(payload["marked_by"], "marked_by")
            record.marked_at = datetime.now(timezone.utc)

        self.session.flush()
        return record

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _load_lesson(self, lesson_id: uuid.UUID | str) -> Lesson | None:
        stmt = select(Lesson).where(
            Lesson.id == self._normalize_uuid(lesson_id, "lesson_id"),
            Lesson.school_id == self._current_school_id(),
        )
        return self.session.scalar(stmt)

    def _load_student(self, student_id: uuid.UUID) -> Student | None:
        stmt = select(Student).where(
            Student.id == student_id,
            Student.school_id == self._current_school_id(),
        )
        return self.session.scalar(stmt)

    def _load_attendance(self, attendance_id: uuid.UUID | str, *, load_relations: bool = False) -> Attendance | None:
        stmt = select(Attendance).join(Lesson).where(
            Attendance.id == self._normalize_uuid(attendance_id, "attendance_id"),
            Lesson.school_id == self._current_school_id(),
        )
        if load_relations:
            stmt = stmt.options(joinedload(Attendance.lesson), joinedload(Attendance.student))
        return self.session.scalar(stmt)

    def _load_attendance_for_lesson(self, lesson_id: uuid.UUID, student_id: uuid.UUID) -> Attendance | None:
        stmt = (
            select(Attendance)
            .where(Attendance.lesson_id == lesson_id, Attendance.student_id == student_id)
        )
        return self.session.scalar(stmt)

    def _ensure_student_enrolled(self, lesson_id: uuid.UUID, student_id: uuid.UUID) -> None:
        student = self._load_student(student_id)
        if student is None:
            raise ValidationError("Aluno inválido para a escola atual")

        enrollment = self.session.scalar(
            select(LessonStudent).where(
                LessonStudent.lesson_id == lesson_id,
                LessonStudent.student_id == student_id,
                LessonStudent.enrollment_status == "enrolled",
            )
        )
        if enrollment is None:
            raise ValidationError("Aluno não está matriculado na aula")

    def _ensure_mutable(self, lesson: Lesson) -> None:
        if lesson.status == "completed":
            raise ValidationError("Aula finalizada não permite alterar presença")
        if lesson.status == "cancelled":
            raise ValidationError("Aula cancelada não permite alterar presença")
