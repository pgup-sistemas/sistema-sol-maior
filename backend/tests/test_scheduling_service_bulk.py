"""Unit tests for SchedulingService.bulk_create_lessons."""

from __future__ import annotations

from datetime import date, time, timedelta

import pytest

from solmaior_backend.db.models.core import AcademicCalendar, Course, Room, Teacher, TeacherAvailability
from solmaior_backend.extensions import db
from solmaior_backend.services.scheduling import SchedulingService


@pytest.fixture
def scheduling_service(tenant_context):
    return SchedulingService()


@pytest.fixture
def teacher(school):
    teacher = Teacher(
        school_id=school.id,
        name="Professor Bulk",
        contract_type="freelance",
    )
    db.session.add(teacher)
    db.session.commit()
    return teacher


@pytest.fixture
def course(school):
    course = Course(
        school_id=school.id,
        name="Teoria Musical",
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
        name="Sala Bulk",
        code="SB",
        capacity=5,
        is_available=True,
    )
    db.session.add(room)
    db.session.commit()
    return room


@pytest.fixture
def availability(teacher: Teacher, room: Room):
    record = TeacherAvailability(
        teacher_id=teacher.id,
        day_of_week=0,
        start_time=time(8, 0),
        end_time=time(18, 0),
        room_id=room.id,
        valid_from=date(2025, 1, 1) - timedelta(days=30),
        valid_until=date(2025, 1, 1) + timedelta(days=30),
    )
    db.session.add(record)
    db.session.commit()
    return record


def _base_payload(course, teacher, room, overrides=None):
    payload = {
        "course_id": course.id,
        "teacher_id": teacher.id,
        "room_id": room.id,
        "start_date": date(2025, 1, 6),
        "end_date": date(2025, 1, 20),
        "weekdays": [0],
        "start_time": time(10, 0),
        "duration": 60,
        "is_group": False,
        "max_students": 1,
        "notes": "Aula recorrente",
        "skip_dates": [],
    }
    if overrides:
        payload.update(overrides)
    return payload


def test_bulk_create_generates_lessons_without_blocks(scheduling_service, course, teacher, room, availability):
    payload = _base_payload(course, teacher, room)

    result = scheduling_service.bulk_create_lessons(payload)

    assert result["total_created"] == 3
    assert result["total_skipped"] == 0


def test_bulk_create_respects_skip_dates(scheduling_service, course, teacher, room, availability):
    payload = _base_payload(course, teacher, room, overrides={"skip_dates": [date(2025, 1, 13)]})

    result = scheduling_service.bulk_create_lessons(payload)

    assert result["total_created"] == 2
    assert any(skip["reason"] == "skip_date" for skip in result["skipped"])


def test_bulk_create_blocks_calendar_periods(scheduling_service, course, teacher, room, availability, school, tenant_context):
    event = AcademicCalendar(
        school_id=school.id,
        title="Feriado",
        start_date=date(2025, 1, 6),
        end_date=date(2025, 1, 6),
        type="holiday",
        blocks_scheduling=True,
        is_recurring=False,
        created_by_id=teacher.id,
    )
    db.session.add(event)
    db.session.commit()

    payload = _base_payload(course, teacher, room)

    result = scheduling_service.bulk_create_lessons(payload)

    assert result["total_created"] == 2
    assert any(skip["reason"] == "calendar_block" for skip in result["skipped"])
