"""Domain services for lesson scheduling and validation rules."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any, Iterable, Optional

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import joinedload

from solmaior_backend.db.models.core import (
    Course,
    Lesson,
    LessonStudent,
    Room,
    Student,
    Teacher,
    TeacherAvailability,
)

from .base import TenantService
from .exceptions import NotFoundError, ValidationError
from .academic_calendar import AcademicCalendarService

BUFFER_MINUTES = 15
ALLOWED_DURATIONS = {30, 45, 60}
ENROLLMENT_STATUSES = {"enrolled", "waitlist", "dropped"}
ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "scheduled": {"confirmed", "cancelled", "rescheduled"},
    "confirmed": {"completed", "cancelled", "rescheduled"},
    "rescheduled": {"scheduled", "confirmed", "cancelled"},
    "cancelled": {"rescheduled"},
    "completed": set(),
}


def _time_add_minutes(source: time, minutes: int) -> time:
    delta = timedelta(minutes=minutes)
    dummy = datetime.combine(date.today(), source) + delta
    return dummy.time()


@dataclass(slots=True)
class LessonDraft:
    course_id: uuid.UUID
    teacher_id: uuid.UUID
    room_id: uuid.UUID
    date: date
    start_time: time
    end_time: time
    duration: int
    is_group: bool
    max_students: int
    status: str = "scheduled"
    notes: Optional[str] = None
    makeup_lesson: bool = False
    original_lesson_id: Optional[uuid.UUID] = None
    lesson_id: Optional[uuid.UUID] = None
    room_capacity: Optional[int] = None


class SchedulingService(TenantService):
    """Encapsulates lesson scheduling rules for the agenda."""

    def draft_lesson(self, payload: dict) -> LessonDraft:
        data = self._parse_payload(payload)
        self._validate_course(data)
        self._validate_teacher(data)
        self._validate_room(data)
        self._check_teacher_availability(data)
        self._check_room_availability(data)
        self._check_teacher_buffer(data)
        self._check_room_capacity(data)
        return data

    def create_lesson(self, payload: dict) -> Lesson:
        draft = self.draft_lesson(payload)
        school_id = self._current_school_id()

        lesson = Lesson(
            school_id=school_id,
            course_id=draft.course_id,
            teacher_id=draft.teacher_id,
            room_id=draft.room_id,
            date=draft.date,
            start_time=draft.start_time,
            end_time=draft.end_time,
            duration=draft.duration,
            is_group=draft.is_group,
            max_students=draft.max_students,
            status=draft.status,
            notes=draft.notes,
            makeup_lesson=draft.makeup_lesson,
            original_lesson_id=draft.original_lesson_id,
        )
        self.session.add(lesson)
        self.session.flush()
        return lesson

    def bulk_create_lessons(self, payload: dict) -> dict[str, Any]:
        start_date: date = payload["start_date"]
        end_date: date = payload["end_date"]
        weekdays: Iterable[int] = payload["weekdays"]
        start_time: time = payload["start_time"]
        duration: int = payload["duration"]
        is_group: bool = payload.get("is_group", False)
        max_students: int = payload.get("max_students", 1)
        notes: str | None = payload.get("notes")
        skip_dates_raw: Iterable[date] = payload.get("skip_dates", []) or []

        skip_dates = {skip for skip in skip_dates_raw}

        created_ids: list[uuid.UUID] = []
        skipped: list[dict[str, Any]] = []

        calendar_service = AcademicCalendarService(self.session)
        calendar_blocks = calendar_service.list_blocks(start=start_date, end=end_date)

        blocked_by_date: dict[date, str] = {}
        for block in calendar_blocks:
            if not block.blocks_scheduling:
                continue
            current = block.start_date
            while current <= block.end_date:
                blocked_by_date.setdefault(current, block.type)
                current += timedelta(days=1)

        current_date = start_date
        while current_date <= end_date:
            if current_date.weekday() not in weekdays:
                current_date += timedelta(days=1)
                continue

            if current_date in skip_dates:
                skipped.append({
                    "date": current_date.isoformat(),
                    "reason": "skip_date",
                })
                current_date += timedelta(days=1)
                continue

            if current_date in blocked_by_date:
                skipped.append({
                    "date": current_date.isoformat(),
                    "reason": "calendar_block",
                    "detail": blocked_by_date[current_date],
                })
                current_date += timedelta(days=1)
                continue

            end_time = _time_add_minutes(start_time, duration)

            lesson_payload = {
                "course_id": payload["course_id"],
                "teacher_id": payload["teacher_id"],
                "room_id": payload["room_id"],
                "date": current_date,
                "start_time": start_time,
                "end_time": end_time,
                "duration": duration,
                "is_group": is_group,
                "max_students": max_students,
                "status": "scheduled",
                "notes": notes,
            }

            try:
                lesson = self.create_lesson(lesson_payload)
            except ValidationError as error:
                skipped.append({
                    "date": current_date.isoformat(),
                    "reason": "validation_error",
                    "detail": str(error),
                })
            else:
                created_ids.append(lesson.id)

            current_date += timedelta(days=1)

        return {
            "created_ids": created_ids,
            "skipped": skipped,
            "total_created": len(created_ids),
            "total_skipped": len(skipped),
        }

    def get_lesson(self, lesson_id: uuid.UUID | str) -> Lesson:
        lesson = self._load_lesson(lesson_id)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")
        return lesson

    def update_lesson(self, lesson_id: uuid.UUID | str, payload: dict) -> Lesson:
        lesson = self._load_lesson(lesson_id)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")

        merged_payload = {
            "course_id": payload.get("course_id", lesson.course_id),
            "teacher_id": payload.get("teacher_id", lesson.teacher_id),
            "room_id": payload.get("room_id", lesson.room_id),
            "date": payload.get("date", lesson.date),
            "start_time": payload.get("start_time", lesson.start_time),
            "end_time": payload.get("end_time", lesson.end_time),
            "duration": payload.get("duration", lesson.duration),
            "is_group": payload.get("is_group", lesson.is_group),
            "max_students": payload.get("max_students", lesson.max_students),
            "status": payload.get("status", lesson.status),
            "notes": payload.get("notes", lesson.notes),
            "makeup_lesson": payload.get("makeup_lesson", lesson.makeup_lesson),
            "original_lesson_id": payload.get("original_lesson_id", lesson.original_lesson_id),
        }

        merged_payload["lesson_id"] = lesson.id
        draft = self.draft_lesson(merged_payload)

        for field, value in {
            "course_id": draft.course_id,
            "teacher_id": draft.teacher_id,
            "room_id": draft.room_id,
            "date": draft.date,
            "start_time": draft.start_time,
            "end_time": draft.end_time,
            "duration": draft.duration,
            "is_group": draft.is_group,
            "max_students": draft.max_students,
            "status": draft.status,
            "notes": draft.notes,
            "makeup_lesson": draft.makeup_lesson,
            "original_lesson_id": draft.original_lesson_id,
        }.items():
            setattr(lesson, field, value)

        self.session.flush()
        return lesson

    def recalc_status(self, lesson_id: uuid.UUID | str, *, now: Optional[datetime] = None) -> Lesson:
        lesson = self._load_lesson(lesson_id, load_relations=False)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")

        clock = now or datetime.utcnow()
        lesson_dt_start = datetime.combine(lesson.date, lesson.start_time)
        lesson_dt_end = datetime.combine(lesson.date, lesson.end_time)

        if lesson.status == "scheduled" and clock >= lesson_dt_start:
            lesson.status = "confirmed"
        if lesson.status == "confirmed" and clock >= lesson_dt_end:
            lesson.status = "completed"

        self.session.flush()
        return lesson

    def cancel_lesson(
        self,
        lesson_id: uuid.UUID | str,
        *,
        reason: str | None = None,
        cancelled_by: uuid.UUID | str | None = None,
        now: datetime | None = None,
    ) -> Lesson:
        lesson = self._load_lesson(lesson_id, load_relations=False)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")

        if lesson.status == "completed":
            raise ValidationError("Não é possível cancelar uma aula que já foi concluída")
        if lesson.status == "cancelled":
            return self.get_lesson(lesson_id)

        lesson.status = "cancelled"
        lesson.cancellation_reason = reason
        moment = now or datetime.utcnow()
        lesson.cancelled_at = moment
        if cancelled_by is not None:
            user_id = self._normalize_uuid(cancelled_by, "cancelled_by")
            lesson.cancelled_by_id = user_id
            lesson.status_changed_by_id = user_id

        self.session.flush()
        return self.get_lesson(lesson_id)

    def change_status(
        self,
        lesson_id: uuid.UUID | str,
        *,
        status: str,
        changed_by: uuid.UUID | str | None = None,
        reason: str | None = None,
        now: datetime | None = None,
    ) -> Lesson:
        lesson = self._load_lesson(lesson_id)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")

        new_status = status.lower()
        valid_statuses = Lesson.status.property.columns[0].type.enums
        if new_status not in valid_statuses:
            raise ValidationError("Status de aula inválido")

        current_status = lesson.status
        if new_status == current_status:
            return lesson

        allowed = ALLOWED_STATUS_TRANSITIONS.get(current_status, set())
        if new_status not in allowed:
            raise ValidationError("Transição de status inválida")

        timestamp = now or datetime.utcnow()
        changed_by_id = None
        if changed_by is not None:
            changed_by_id = self._normalize_uuid(changed_by, "changed_by")

        if new_status == "cancelled":
            if not reason:
                raise ValidationError("Motivo é obrigatório para cancelamento")
            return self.cancel_lesson(
                lesson_id,
                reason=reason,
                cancelled_by=changed_by_id or changed_by,
                now=timestamp,
            )

        lesson.status = new_status
        if changed_by_id is not None:
            lesson.status_changed_by_id = changed_by_id

        # Clear cancellation metadata when leaving cancelled state
        if current_status == "cancelled":
            lesson.cancellation_reason = None
            lesson.cancelled_at = None
            lesson.cancelled_by_id = None

        if new_status == "confirmed":
            lesson.confirmed_at = timestamp
        elif new_status == "completed":
            lesson.completed_at = timestamp
        elif new_status == "rescheduled":
            lesson.rescheduled_at = timestamp

        self.session.flush()
        return lesson

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _parse_payload(self, payload: dict) -> LessonDraft:
        try:
            course_id = self._normalize_uuid(payload["course_id"], "course_id")
            teacher_id = self._normalize_uuid(payload["teacher_id"], "teacher_id")
            room_id = self._normalize_uuid(payload["room_id"], "room_id")
        except KeyError as exc:
            raise ValidationError(f"Campo obrigatório ausente: {exc.args[0]}") from exc

        date_value = payload.get("date")
        if not isinstance(date_value, date):
            raise ValidationError("date deve ser uma data válida")

        start_time = payload.get("start_time")
        end_time = payload.get("end_time")
        duration = payload.get("duration")

        if not isinstance(start_time, time) or not isinstance(end_time, time):
            raise ValidationError("Horários de início e fim são obrigatórios")
        if end_time <= start_time:
            raise ValidationError("end_time deve ser maior que start_time")

        if not isinstance(duration, int):
            raise ValidationError("duration deve ser inteiro")
        if duration not in ALLOWED_DURATIONS:
            raise ValidationError("duration deve ser 30, 45 ou 60 minutos")
        expected_end = _time_add_minutes(start_time, duration)
        if expected_end != end_time:
            raise ValidationError("end_time não corresponde à duration")

        is_group = bool(payload.get("is_group", False))
        try:
            max_students = int(payload.get("max_students", 1))
        except (TypeError, ValueError) as exc:
            raise ValidationError("max_students deve ser um inteiro positivo") from exc
        if max_students <= 0:
            raise ValidationError("max_students deve ser um inteiro positivo")

        notes = payload.get("notes")
        makeup_lesson = bool(payload.get("makeup_lesson", False))
        original_lesson_id = payload.get("original_lesson_id")
        if original_lesson_id is not None:
            original_lesson_id = self._normalize_uuid(original_lesson_id, "original_lesson_id")

        status = payload.get("status", "scheduled")
        if status not in Lesson.status.property.columns[0].type.enums:
            raise ValidationError("Status de aula inválido")

        lesson_id = payload.get("lesson_id")
        if lesson_id is not None:
            lesson_id = self._normalize_uuid(lesson_id, "lesson_id")

        return LessonDraft(
            course_id=course_id,
            teacher_id=teacher_id,
            room_id=room_id,
            date=date_value,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            is_group=is_group,
            max_students=max_students,
            status=status,
            notes=notes,
            makeup_lesson=makeup_lesson,
            original_lesson_id=original_lesson_id,
            lesson_id=lesson_id,
        )

    def _load_lesson(self, lesson_id: uuid.UUID | str, *, load_relations: bool = True) -> Lesson | None:
        school_id = self._current_school_id()
        lesson_uuid = self._normalize_uuid(lesson_id, "lesson_id")
        stmt = select(Lesson).where(Lesson.id == lesson_uuid, Lesson.school_id == school_id)
        if load_relations:
            stmt = stmt.options(joinedload(Lesson.course), joinedload(Lesson.teacher), joinedload(Lesson.room))
        return self.session.scalar(stmt)

    def _validate_course(self, draft: LessonDraft) -> None:
        school_id = self._current_school_id()
        course = self.session.scalar(
            select(Course).where(Course.id == draft.course_id, Course.school_id == school_id, Course.is_active.is_(True))
        )
        if course is None:
            raise ValidationError("Curso inválido ou inativo")
        if draft.is_group and not course.group_allowed:
            raise ValidationError("Curso não permite aulas em grupo")
        if draft.is_group and draft.max_students > course.max_group_size:
            raise ValidationError("Quantidade de alunos excede limite do curso")
        if not draft.is_group and draft.max_students != 1:
            raise ValidationError("Aulas individuais devem ter max_students=1")

    def _validate_teacher(self, draft: LessonDraft) -> None:
        school_id = self._current_school_id()
        teacher = self.session.scalar(
            select(Teacher).where(Teacher.id == draft.teacher_id, Teacher.school_id == school_id, Teacher.is_active.is_(True))
        )
        if teacher is None:
            raise ValidationError("Professor inválido ou inativo")

    def _validate_room(self, draft: LessonDraft) -> None:
        school_id = self._current_school_id()
        room = self.session.scalar(
            select(Room).where(Room.id == draft.room_id, Room.school_id == school_id, Room.is_available.is_(True))
        )
        if room is None:
            raise ValidationError("Sala inválida ou indisponível")
        draft.room_capacity = room.capacity

    def _check_teacher_availability(self, draft: LessonDraft) -> None:
        day_index = draft.date.weekday()
        availability_stmt = select(TeacherAvailability).where(
            TeacherAvailability.teacher_id == draft.teacher_id,
            TeacherAvailability.is_active.is_(True),
            TeacherAvailability.day_of_week == day_index,
            TeacherAvailability.start_time <= draft.start_time,
            TeacherAvailability.end_time >= draft.end_time,
            or_(
                TeacherAvailability.valid_from.is_(None),
                TeacherAvailability.valid_from <= draft.date,
            ),
            or_(
                TeacherAvailability.valid_until.is_(None),
                TeacherAvailability.valid_until >= draft.date,
            ),
        )
        availability = self.session.scalar(availability_stmt)
        if availability is None:
            raise ValidationError("Professor indisponível no horário informado")

    def _check_room_availability(self, draft: LessonDraft) -> None:
        school_id = self._current_school_id()
        overlap_stmt = select(Lesson.id).where(
            Lesson.school_id == school_id,
            Lesson.room_id == draft.room_id,
            Lesson.date == draft.date,
            Lesson.status.notin_(["cancelled", "rescheduled"]),
            or_(
                and_(Lesson.start_time >= draft.start_time, Lesson.start_time < draft.end_time),
                and_(Lesson.end_time > draft.start_time, Lesson.end_time <= draft.end_time),
                and_(Lesson.start_time <= draft.start_time, Lesson.end_time >= draft.end_time),
            ),
        )
        if draft.lesson_id is not None:
            overlap_stmt = overlap_stmt.where(Lesson.id != draft.lesson_id)
        if self.session.scalar(overlap_stmt) is not None:
            raise ValidationError("Sala já ocupada no horário informado")

    def _check_teacher_buffer(self, draft: LessonDraft) -> None:
        school_id = self._current_school_id()
        buffer_delta = timedelta(minutes=BUFFER_MINUTES)
        check_stmt = select(Lesson).where(
            Lesson.school_id == school_id,
            Lesson.teacher_id == draft.teacher_id,
            Lesson.date == draft.date,
            Lesson.status.notin_(["cancelled", "rescheduled"]),
        )
        for lesson in self.session.scalars(check_stmt):
            if draft.lesson_id is not None and lesson.id == draft.lesson_id:
                continue
            existing_start = datetime.combine(lesson.date, lesson.start_time)
            existing_end = datetime.combine(lesson.date, lesson.end_time)
            new_start = datetime.combine(draft.date, draft.start_time)
            new_end = datetime.combine(draft.date, draft.end_time)

            if existing_end + buffer_delta > new_start and existing_start < new_start:
                raise ValidationError("Professor precisa de intervalo mínimo de 15 minutos entre aulas")
            if new_end + buffer_delta > existing_start and new_start < existing_start:
                raise ValidationError("Professor precisa de intervalo mínimo de 15 minutos entre aulas")

    def _check_room_capacity(self, draft: LessonDraft) -> None:
        capacity = draft.room_capacity
        if capacity is None:
            room = self.session.scalar(select(Room.capacity).where(Room.id == draft.room_id))
            capacity = room if room is not None else None
        if capacity is None:
            raise ValidationError("Sala inválida")
        if draft.max_students > capacity:
            raise ValidationError("Capacidade da sala excedida")

    def list_lessons(
        self,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        teacher_id: uuid.UUID | None = None,
        room_id: uuid.UUID | None = None,
        course_id: uuid.UUID | None = None,
        status: Iterable[str] | None = None,
        page: int = 1,
        page_size: int | None = None,
    ) -> dict[str, Any]:
        school_id = self._current_school_id()
        filters = [Lesson.school_id == school_id]

        if start_date:
            filters.append(Lesson.date >= start_date)
        if end_date:
            filters.append(Lesson.date <= end_date)
        if teacher_id:
            filters.append(Lesson.teacher_id == self._normalize_uuid(teacher_id, "teacher_id"))
        if room_id:
            filters.append(Lesson.room_id == self._normalize_uuid(room_id, "room_id"))
        if course_id:
            filters.append(Lesson.course_id == self._normalize_uuid(course_id, "course_id"))
        if status:
            filters.append(Lesson.status.in_(tuple(status)))

        page = max(page, 1)
        page_size = page_size or 50

        stmt = (
            select(Lesson)
            .options(joinedload(Lesson.course), joinedload(Lesson.teacher), joinedload(Lesson.room))
            .where(*filters)
            .order_by(Lesson.date, Lesson.start_time)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        count_stmt = select(func.count(Lesson.id)).where(*filters)

        items = list(self.session.scalars(stmt))
        total = self.session.scalar(count_stmt) or 0

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    # ------------------------------------------------------------------
    # Lesson participants
    # ------------------------------------------------------------------
    def list_lesson_students(self, lesson_id: uuid.UUID | str) -> list[LessonStudent]:
        lesson = self.get_lesson(lesson_id)
        stmt = (
            select(LessonStudent)
            .options(joinedload(LessonStudent.student))
            .where(LessonStudent.lesson_id == lesson.id)
            .order_by(LessonStudent.enrolled_at)
        )
        return list(self.session.scalars(stmt))

    def add_lesson_student(
        self,
        lesson_id: uuid.UUID | str,
        student_id: uuid.UUID | str,
        *,
        enrollment_status: str | None = None,
    ) -> LessonStudent:
        lesson = self.get_lesson(lesson_id)
        student_uuid = self._normalize_uuid(student_id, "student_id")
        student = self.session.scalar(
            select(Student).where(Student.id == student_uuid, Student.school_id == self._current_school_id())
        )
        if student is None:
            raise ValidationError("Aluno inválido para a escola atual")

        # Check existing link
        existing = self.session.scalar(
            select(LessonStudent)
            .options(joinedload(LessonStudent.student))
            .where(
                LessonStudent.lesson_id == lesson.id,
                LessonStudent.student_id == student_uuid,
            )
        )
        if existing:
            if existing.enrollment_status == "dropped":
                total_enrolled = self._count_enrolled(lesson.id)
                desired_status = enrollment_status or "enrolled"
                final_status = self._resolve_enrollment_status(lesson, desired_status, total_enrolled)
                existing.enrollment_status = final_status
                existing.dropped_at = None
                if existing.student is None:
                    existing.student = student
                self.session.flush()
                return existing
            raise ValidationError("Aluno já vinculado à aula")

        # Capacity checks
        total_enrolled = self._count_enrolled(lesson.id)

        desired_status = enrollment_status or "enrolled"
        final_status = self._resolve_enrollment_status(lesson, desired_status, total_enrolled)

        record = LessonStudent(
            lesson_id=lesson.id,
            student_id=student_uuid,
            enrollment_status=final_status,
        )
        record.student = student
        self.session.add(record)
        self.session.flush()
        return record

    def remove_lesson_student(self, lesson_id: uuid.UUID | str, student_id: uuid.UUID | str) -> None:
        lesson = self.get_lesson(lesson_id)
        student_uuid = self._normalize_uuid(student_id, "student_id")
        link = self.session.scalar(
            select(LessonStudent).where(
                LessonStudent.lesson_id == lesson.id,
                LessonStudent.student_id == student_uuid,
            )
        )
        if link is None:
            raise NotFoundError("Aluno não está vinculado à aula")

        if link.enrollment_status == "enrolled":
            link.enrollment_status = "dropped"
            link.dropped_at = datetime.utcnow()
        else:
            self.session.delete(link)

        self.session.flush()

    def _resolve_enrollment_status(
        self,
        lesson: Lesson,
        requested_status: str,
        total_enrolled: int,
    ) -> str:
        if requested_status not in ENROLLMENT_STATUSES:
            raise ValidationError("Status de matrícula inválido")

        if requested_status != "enrolled":
            return requested_status

        limit = lesson.max_students if lesson.is_group else 1
        if total_enrolled >= limit:
            return "waitlist"
        return "enrolled"

    def _count_enrolled(self, lesson_id: uuid.UUID) -> int:
        return (
            self.session.scalar(
                select(func.count(LessonStudent.id)).where(
                    LessonStudent.lesson_id == lesson_id,
                    LessonStudent.enrollment_status == "enrolled",
                )
            )
            or 0
        )
