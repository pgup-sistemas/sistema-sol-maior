"""Unit tests for SchedulingService business rules."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from uuid import uuid4

import pytest

from solmaior_backend.db.models.core import Course, Room, Student, Teacher, TeacherAvailability
from solmaior_backend.extensions import db
from solmaior_backend.services.exceptions import ValidationError
from solmaior_backend.services.scheduling import SchedulingService

LESSON_DATE = date(2025, 1, 6)  # Monday reference used across tests


@pytest.fixture
def scheduling_service(tenant_context):
    return SchedulingService()


@pytest.fixture
def teacher(school):
    teacher = Teacher(
        school_id=school.id,
        name="Professor",
        contract_type="freelance",
    )
    db.session.add(teacher)
    db.session.commit()
    return teacher


@pytest.fixture
def course(school):
    course = Course(
        school_id=school.id,
        name="Piano Adulto",
        instrument="piano",
        level="beginner",
        lesson_duration=60,
        group_allowed=True,
        max_group_size=6,
    )
    db.session.add(course)
    db.session.commit()
    return course


@pytest.fixture
def room(school):
    room = Room(
        school_id=school.id,
        name="Sala 1",
        code="S1",
        capacity=4,
        is_available=True,
    )
    db.session.add(room)
    db.session.commit()
    return room


@pytest.fixture
def student(school):
    record = Student(
        school_id=school.id,
        name="Aluno 1",
        date_of_birth=date(2010, 1, 1),
        status="active",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def availability(teacher: Teacher, room: Room):
    rec = TeacherAvailability(
        teacher_id=teacher.id,
        day_of_week=LESSON_DATE.weekday(),
        start_time=time(9, 0),
        end_time=time(18, 0),
        room_id=room.id,
        valid_from=LESSON_DATE - timedelta(days=30),  # Valid 30 days before
        valid_until=LESSON_DATE + timedelta(days=30),  # Valid 30 days after
    )
    db.session.add(rec)
    db.session.commit()
    return rec


@pytest.fixture
def build_payload(course: Course, teacher: Teacher, room: Room):
    def _build(**overrides):
        payload = {
            "course_id": course.id,
            "teacher_id": teacher.id,
            "room_id": room.id,
            "date": LESSON_DATE,
            "start_time": time(10, 0),
            "end_time": time(11, 0),
            "duration": 60,
            "is_group": False,
            "max_students": 1,
        }
        payload.update(overrides)
        return payload

    return _build


def test_create_lesson_valid_flow(scheduling_service, build_payload, availability):
    payload = build_payload()
    lesson = scheduling_service.create_lesson(payload)

    assert lesson.id is not None
    assert lesson.status == "scheduled"
    assert lesson.start_time == payload["start_time"]


def test_prevents_room_overlap(scheduling_service, build_payload, availability):
    scheduling_service.create_lesson(build_payload())

    with pytest.raises(ValidationError) as exc:
        scheduling_service.create_lesson(build_payload())

    assert "Sala já ocupada" in str(exc.value)


def test_enforces_teacher_buffer(scheduling_service, build_payload, availability):
    scheduling_service.create_lesson(build_payload())

    conflicting_payload = build_payload(
        start_time=time(11, 0),
        end_time=time(11, 30),
        duration=30,
    )

    with pytest.raises(ValidationError) as exc:
        scheduling_service.create_lesson(conflicting_payload)

    assert "intervalo mínimo" in str(exc.value)


def test_respects_room_capacity_for_group_lessons(scheduling_service, build_payload, availability):
    with pytest.raises(ValidationError) as exc:
        scheduling_service.create_lesson(build_payload(is_group=True, max_students=5))

    assert "Capacidade da sala" in str(exc.value)


def test_teacher_availability_required(scheduling_service, build_payload):
    with pytest.raises(ValidationError) as exc:
        scheduling_service.create_lesson(build_payload())

    assert "Professor indisponível" in str(exc.value)


def test_recalc_status_transitions(scheduling_service, build_payload, availability):
    payload = build_payload()
    lesson = scheduling_service.create_lesson(payload)

    mid_time = datetime.combine(payload["date"], payload["start_time"]) + timedelta(minutes=30)
    scheduling_service.recalc_status(lesson.id, now=mid_time)
    assert lesson.status == "confirmed"

    end_time = datetime.combine(payload["date"], payload["end_time"]) + timedelta(minutes=5)
    scheduling_service.recalc_status(lesson.id, now=end_time)
    assert lesson.status == "completed"


def test_add_lesson_student_enrolled(scheduling_service, build_payload, availability, student, school):
    lesson = scheduling_service.create_lesson(build_payload(is_group=False, max_students=1))

    record = scheduling_service.add_lesson_student(lesson.id, student.id)

    assert record.enrollment_status == "enrolled"
    assert record.student_id == student.id


def test_add_lesson_student_waitlist_when_full(scheduling_service, build_payload, availability, student, school):
    lesson = scheduling_service.create_lesson(build_payload(is_group=True, max_students=1))

    first_student = Student(
        school_id=school.id,
        name="Aluno 2",
        date_of_birth=date(2010, 2, 2),
        status="active",
    )
    db.session.add(first_student)
    db.session.commit()
    scheduling_service.add_lesson_student(lesson.id, first_student.id)

    waitlisted = scheduling_service.add_lesson_student(lesson.id, student.id)

    assert waitlisted.enrollment_status == "waitlist"


def test_remove_lesson_student_marks_dropped(scheduling_service, build_payload, availability, student):
    lesson = scheduling_service.create_lesson(build_payload(is_group=True, max_students=2))
    record = scheduling_service.add_lesson_student(lesson.id, student.id)

    scheduling_service.remove_lesson_student(lesson.id, student.id)

    assert record.enrollment_status == "dropped"
    assert record.dropped_at is not None


def test_change_status_confirms_lesson(scheduling_service, build_payload, availability):
    lesson = scheduling_service.create_lesson(build_payload())
    now = datetime(2025, 1, 6, 9, 0, 0)
    updated = scheduling_service.change_status(
        lesson.id,
        status="confirmed",
        changed_by=uuid4(),
        now=now,
    )

    assert updated.status == "confirmed"
    assert updated.confirmed_at == now
    assert updated.status_changed_by_id is not None


def test_change_status_requires_valid_transition(scheduling_service, build_payload, availability):
    lesson = scheduling_service.create_lesson(build_payload())

    with pytest.raises(ValidationError):
        scheduling_service.change_status(lesson.id, status="completed")


def test_change_status_cancel_requires_reason(scheduling_service, build_payload, availability):
    lesson = scheduling_service.create_lesson(build_payload())

    with pytest.raises(ValidationError):
        scheduling_service.change_status(lesson.id, status="cancelled")

    updated = scheduling_service.change_status(
        lesson.id,
        status="cancelled",
        reason="Aluno faltou",
        changed_by=uuid4(),
    )

    assert updated.status == "cancelled"
    assert updated.cancellation_reason == "Aluno faltou"
