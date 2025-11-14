"""REST endpoints for lesson scheduling."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.lessons import (
    AttendanceCreate,
    AttendanceListResponse,
    AttendanceResponse,
    AttendanceUpdate,
    AttendanceReportGroup,
    AttendanceReportItem,
    AttendanceReportResponse,
    AttendanceReportTotals,
    CalendarEvent,
    CalendarResponse,
    LessonCreate,
    LessonListResponse,
    LessonBulkCreateRequest,
    LessonBulkCreateResult,
    LessonMediaCreate,
    LessonMediaListResponse,
    LessonMediaResponse,
    LessonResponse,
    LessonStatusUpdate,
    LessonStudentCreate,
    LessonStudentListResponse,
    LessonStudentResponse,
    LessonUpdate,
    FULLCALENDAR_EVENT_COLORS,
)
from solmaior_backend.services.attendance import AttendanceService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.lesson_media import LessonMediaService
from solmaior_backend.services.scheduling import SchedulingService

lessons_bp = Blueprint("lessons", __name__, url_prefix="/lessons")

def _parse_uuid(value: str | UUID | None) -> UUID | None:
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Identificador inválido") from exc


def _service() -> SchedulingService:
    return SchedulingService()


def _attendance_service() -> AttendanceService:
    return AttendanceService()


def _media_service() -> LessonMediaService:
    return LessonMediaService()


def _handle_validation(error: ValidationError):
    errors = getattr(error, "errors", None)
    if callable(errors):
        return jsonify({"detail": "Erro de validação", "errors": errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    return jsonify({"detail": str(error)}), 404


@lessons_bp.get("/")
def list_lessons():
    service = _service()

    try:
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        teacher_id = request.args.get("teacher_id")
        room_id = request.args.get("room_id")
        course_id = request.args.get("course_id")
        status = request.args.getlist("status") or None
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 50))

        start_date_parsed = datetime.fromisoformat(start_date).date() if start_date else None
        end_date_parsed = datetime.fromisoformat(end_date).date() if end_date else None
        result = service.list_lessons(
            start_date=start_date_parsed,
            end_date=end_date_parsed,
            teacher_id=_parse_uuid(teacher_id),
            room_id=_parse_uuid(room_id),
            course_id=_parse_uuid(course_id),
            status=status,
            page=page,
            page_size=page_size,
        )
    except ValueError as error:
        return jsonify({"detail": str(error)}), 400
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonListResponse(
        items=[LessonResponse.model_validate(item) for item in result["items"]],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
    )
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.post("/")
def create_lesson():
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = LessonCreate.model_validate(payload)
        lesson = service.create_lesson(schema.model_dump())
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonResponse.model_validate(lesson)
    return jsonify(response.model_dump(mode="json")), 201


@lessons_bp.post("/bulk-create")
def bulk_create_lessons():
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = LessonBulkCreateRequest.model_validate(payload)
        result = service.bulk_create_lessons(schema.model_dump())
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonBulkCreateResult.model_validate(result)
    return jsonify(response.model_dump(mode="json")), 201


@lessons_bp.get("/<uuid:lesson_id>")
def get_lesson(lesson_id: UUID):
    service = _service()
    try:
        lesson = service.get_lesson(lesson_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = LessonResponse.model_validate(lesson)
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.patch("/<uuid:lesson_id>")
def update_lesson(lesson_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = LessonUpdate.model_validate(payload)
        lesson = service.update_lesson(lesson_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return _handle_pydantic(error)
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonResponse.model_validate(lesson)
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.put("/<uuid:lesson_id>/status")
def change_lesson_status(lesson_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = LessonStatusUpdate.model_validate(payload)
        lesson = service.change_status(
            lesson_id,
            status=schema.status,
            reason=schema.reason,
            changed_by=schema.changed_by,
        )
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonResponse.model_validate(lesson)
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.delete("/<uuid:lesson_id>")
def cancel_lesson(lesson_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}
    reason = payload.get("reason")
    cancelled_by = payload.get("cancelled_by")

    try:
        lesson = service.cancel_lesson(lesson_id, reason=reason, cancelled_by=cancelled_by)
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonResponse.model_validate(lesson)
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.get("/calendar")
def calendar_view():
    service = _service()
    start = request.args.get("start")
    end = request.args.get("end")
    teacher_id = request.args.get("teacher_id")
    room_id = request.args.get("room_id")
    course_id = request.args.get("course_id")
    status = request.args.getlist("status") or None

    try:
        start_date = datetime.fromisoformat(start).date() if start else None
        end_date = datetime.fromisoformat(end).date() if end else None
        result = service.list_lessons(
            start_date=start_date,
            end_date=end_date,
            teacher_id=_parse_uuid(teacher_id),
            room_id=_parse_uuid(room_id),
            course_id=_parse_uuid(course_id),
            status=status,
            page_size=500,
        )
    except ValueError as error:
        return jsonify({"detail": str(error)}), 400
    except ValidationError as error:
        return _handle_validation(error)

    events = []
    for lesson in result["items"]:
        start_dt = datetime.combine(lesson.date, lesson.start_time)
        end_dt = datetime.combine(lesson.date, lesson.end_time)
        color = FULLCALENDAR_EVENT_COLORS.get(lesson.status, "#2563eb")
        events.append(
            CalendarEvent(
                id=lesson.id,
                title=f"{lesson.course.name} - {lesson.teacher.name}",
                start=start_dt,
                end=end_dt,
                extendedProps={
                    "status": lesson.status,
                    "room": lesson.room.name,
                    "is_group": lesson.is_group,
                    "max_students": lesson.max_students,
                },
                backgroundColor=color,
                borderColor=color,
            )
        )

    response = CalendarResponse(items=events)
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.get("/<uuid:lesson_id>/students")
def list_lesson_students(lesson_id: UUID):
    service = _service()
    try:
        items = service.list_lesson_students(lesson_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = LessonStudentListResponse(
        items=[
            LessonStudentResponse(
                id=item.id,
                lesson_id=item.lesson_id,
                student_id=item.student_id,
                enrollment_status=item.enrollment_status,
                enrolled_at=item.enrolled_at,
                dropped_at=item.dropped_at,
                student_name=item.student.name if item.student else None,
            )
            for item in items
        ]
    )
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.post("/<uuid:lesson_id>/students")
def add_lesson_student(lesson_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = LessonStudentCreate.model_validate(payload)
        record = service.add_lesson_student(
            lesson_id,
            student_id=schema.student_id,
            enrollment_status=schema.enrollment_status,
        )
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonStudentResponse(
        id=record.id,
        lesson_id=record.lesson_id,
        student_id=record.student_id,
        enrollment_status=record.enrollment_status,
        enrolled_at=record.enrolled_at,
        dropped_at=record.dropped_at,
        student_name=record.student.name if record.student else None,
    )
    return jsonify(response.model_dump(mode="json")), 201


@lessons_bp.delete("/<uuid:lesson_id>/students/<uuid:student_id>")
def remove_lesson_student(lesson_id: UUID, student_id: UUID):
    service = _service()

    try:
        service.remove_lesson_student(lesson_id, student_id)
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    return jsonify({"detail": "Aluno removido da aula"})


@lessons_bp.get("/<uuid:lesson_id>/attendance")
def list_lesson_attendance(lesson_id: UUID):
    service = _attendance_service()
    try:
        records = service.list_attendance(lesson_id=lesson_id)
    except ValidationError as error:
        return _handle_validation(error)

    response = AttendanceListResponse(
        items=[AttendanceResponse.model_validate(record) for record in records]
    )
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.post("/<uuid:lesson_id>/attendance")
def mark_lesson_attendance(lesson_id: UUID):
    service = _attendance_service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = AttendanceCreate.model_validate(payload)
        record = service.mark_attendance(lesson_id, schema.model_dump())
    except (PydanticValidationError, ValidationError) as error:
        if isinstance(error, PydanticValidationError):
            return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
        return _handle_validation(error)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = AttendanceResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json")), 201


@lessons_bp.get("/<uuid:lesson_id>/media")
def list_lesson_media(lesson_id: UUID):
    service = _media_service()
    records = service.list_media(lesson_id=lesson_id)
    response = LessonMediaListResponse(
        items=[LessonMediaResponse.model_validate(record) for record in records]
    )
    return jsonify(response.model_dump(mode="json"))


@lessons_bp.post("/<uuid:lesson_id>/media")
def add_lesson_media(lesson_id: UUID):
    service = _media_service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = LessonMediaCreate.model_validate(payload)
        record = service.add_media(lesson_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = LessonMediaResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json")), 201


attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@attendance_bp.get("/")
def list_attendance():
    service = _attendance_service()
    status = request.args.getlist("status") or None
    lesson_id = request.args.get("lesson_id")
    student_id = request.args.get("student_id")

    try:
        records = service.list_attendance(
            lesson_id=_parse_uuid(lesson_id),
            student_id=_parse_uuid(student_id),
            status=status,
        )
    except ValidationError as error:
        return _handle_validation(error)

    response = AttendanceListResponse(
        items=[AttendanceResponse.model_validate(record) for record in records]
    )
    return jsonify(response.model_dump(mode="json"))


@attendance_bp.put("/<uuid:attendance_id>")
def update_attendance(attendance_id: UUID):
    service = _attendance_service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = AttendanceUpdate.model_validate(payload)
        record = service.update_attendance(attendance_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = AttendanceResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@attendance_bp.get("/report")
def attendance_report():
    service = _attendance_service()
    status = request.args.getlist("status") or None
    group_by = request.args.getlist("group_by") or None
    start_date_raw = request.args.get("start_date")
    end_date_raw = request.args.get("end_date")
    teacher_id = request.args.get("teacher_id")
    course_id = request.args.get("course_id")
    student_id = request.args.get("student_id")

    try:
        start_date = date.fromisoformat(start_date_raw) if start_date_raw else None
        end_date = date.fromisoformat(end_date_raw) if end_date_raw else None
    except ValueError as error:
        return jsonify({"detail": "Datas inválidas", "errors": [str(error)]}), 400

    try:
        report = service.attendance_report(
            start_date=start_date,
            end_date=end_date,
            group_by=group_by,
            teacher_id=_parse_uuid(teacher_id),
            course_id=_parse_uuid(course_id),
            student_id=_parse_uuid(student_id),
            status=status,
        )
    except ValidationError as error:
        return _handle_validation(error)

    items: list[AttendanceReportItem] = []
    for item in report:
        group = AttendanceReportGroup(**item["group"])
        totals = AttendanceReportTotals(**item["totals"])
        items.append(AttendanceReportItem(group=group, totals=totals))

    response = AttendanceReportResponse(items=items)
    return jsonify(response.model_dump(mode="json"))


__all__ = ["lessons_bp"]
