"""Integration tests for lessons API endpoints."""

from __future__ import annotations

from datetime import date, time, timedelta
from uuid import uuid4

import pytest

from solmaior_backend.db.models.core import AcademicCalendar, Course, Lesson, Room, Student, Teacher, TeacherAvailability
from solmaior_backend.extensions import db

LESSON_DATE = date(2025, 1, 6)


@pytest.fixture
def teacher(school):
    teacher = Teacher(
        school_id=school.id,
        name="Professora Ana",
        contract_type="freelance",
    )
    db.session.add(teacher)
    db.session.commit()
    return teacher


@pytest.fixture
def course(school):
    course = Course(
        school_id=school.id,
        name="Violão Intermediário",
        instrument="guitar",
        level="intermediate",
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
        name="Sala A",
        code="A1",
        capacity=4,
        is_available=True,
    )
    db.session.add(room)
    db.session.commit()
    return room


@pytest.fixture
def availability(teacher, room):
    record = TeacherAvailability(
        teacher_id=teacher.id,
        day_of_week=LESSON_DATE.weekday(),
        start_time=time(9, 0),
        end_time=time(18, 0),
        room_id=room.id,
        valid_from=LESSON_DATE - timedelta(days=30),  # Valid 30 days before
        valid_until=LESSON_DATE + timedelta(days=30),  # Valid 30 days after
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def lesson_payload(course, teacher, room):
    return {
        "course_id": str(course.id),
        "teacher_id": str(teacher.id),
        "room_id": str(room.id),
        "date": LESSON_DATE.isoformat(),
        "start_time": time(10, 0).isoformat(),
        "end_time": time(11, 0).isoformat(),
        "duration": 60,
        "is_group": False,
        "max_students": 1,
    }


@pytest.fixture
def student_payload(school):
    record = Student(
        school_id=school.id,
        name="Aluno API",
        date_of_birth=date(2010, 3, 3),
        status="active",
    )
    db.session.add(record)
    db.session.commit()
    return record


def _create_lesson(client, tenant_headers, payload):
    response = client.post("/api/lessons/", json=payload, headers=tenant_headers())
    assert response.status_code == 201
    return response.get_json()["id"]


def test_create_and_list_lessons(client, tenant_headers, lesson_payload, availability):
    create = client.post("/api/lessons/", json=lesson_payload, headers=tenant_headers())
    if create.status_code != 201:
        print(f"Error response: {create.get_json()}")
    assert create.status_code == 201

    list_resp = client.get("/api/lessons/", headers=tenant_headers())
    assert list_resp.status_code == 200
    data = list_resp.get_json()
    assert data["total"] == 1
    assert data["items"][0]["teacher_id"] == lesson_payload["teacher_id"]


def test_calendar_view_returns_fullcalendar_payload(client, tenant_headers, lesson_payload, availability):
    client.post("/api/lessons/", json=lesson_payload, headers=tenant_headers())

    calendar = client.get(
        "/api/lessons/calendar",
        query_string={"start": "2025-01-01", "end": "2025-01-31"},
        headers=tenant_headers(),
    )
    assert calendar.status_code == 200
    events = calendar.get_json()["items"]
    assert len(events) == 1
    event = events[0]
    assert event["title"].startswith("Violão Intermediário")
    assert event["extendedProps"]["room"] == "Sala A"


def test_update_lesson(client, tenant_headers, lesson_payload, availability):
    create = client.post("/api/lessons/", json=lesson_payload, headers=tenant_headers())
    lesson_id = create.get_json()["id"]

    update_payload = {"notes": "Trazer material extra"}
    update = client.patch(f"/api/lessons/{lesson_id}", json=update_payload, headers=tenant_headers())
    assert update.status_code == 200
    assert update.get_json()["notes"] == "Trazer material extra"


def test_cancel_lesson(client, tenant_headers, lesson_payload, availability):
    create = client.post("/api/lessons/", json=lesson_payload, headers=tenant_headers())
    lesson_id = create.get_json()["id"]

    cancel = client.delete(
        f"/api/lessons/{lesson_id}",
        json={"reason": "Professor indisposto", "cancelled_by": str(uuid4())},
        headers=tenant_headers(),
    )
    assert cancel.status_code == 200
    cancel_data = cancel.get_json()
    assert cancel_data["status"] == "cancelled"
    assert cancel_data["cancellation_reason"] == "Professor indisposto"


def test_create_lesson_requires_availability(client, tenant_headers, lesson_payload):
    response = client.post("/api/lessons/", json=lesson_payload, headers=tenant_headers())
    assert response.status_code == 422 or response.status_code == 400
    assert "Professor indisponível" in response.get_json()["detail"]


def test_add_student_to_lesson(client, tenant_headers, lesson_payload, availability, student_payload):
    lesson_id = _create_lesson(client, tenant_headers, {**lesson_payload, "is_group": True, "max_students": 2})

    response = client.post(
        f"/api/lessons/{lesson_id}/students",
        json={"student_id": str(student_payload.id)},
        headers=tenant_headers(),
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["student_id"] == str(student_payload.id)
    assert data["enrollment_status"] == "enrolled"


def test_waitlist_when_lesson_full(client, tenant_headers, lesson_payload, availability, student_payload, school):
    lesson_id = _create_lesson(client, tenant_headers, {**lesson_payload, "is_group": True, "max_students": 1})

    another_student = Student(
        school_id=school.id,
        name="Aluno cheio",
        date_of_birth=date(2010, 4, 4),
        status="active",
    )
    db.session.add(another_student)
    db.session.commit()

    client.post(
        f"/api/lessons/{lesson_id}/students",
        json={"student_id": str(another_student.id)},
        headers=tenant_headers(),
    )

    waitlist_response = client.post(
        f"/api/lessons/{lesson_id}/students",
        json={"student_id": str(student_payload.id)},
        headers=tenant_headers(),
    )
    assert waitlist_response.status_code == 201
    assert waitlist_response.get_json()["enrollment_status"] == "waitlist"


def test_remove_student_from_lesson(client, tenant_headers, lesson_payload, availability, student_payload):
    lesson_id = _create_lesson(client, tenant_headers, {**lesson_payload, "is_group": True, "max_students": 2})

    add_response = client.post(
        f"/api/lessons/{lesson_id}/students",
        json={"student_id": str(student_payload.id)},
        headers=tenant_headers(),
    )
    assert add_response.status_code == 201

    delete_response = client.delete(
        f"/api/lessons/{lesson_id}/students/{student_payload.id}",
        headers=tenant_headers(),
    )
    assert delete_response.status_code == 200
    assert "Aluno removido" in delete_response.get_json()["detail"]


def test_change_lesson_status_success(client, tenant_headers, lesson_payload, availability):
    lesson_id = _create_lesson(client, tenant_headers, lesson_payload)
    payload = {"status": "confirmed", "changed_by": str(uuid4())}

    response = client.put(
        f"/api/lessons/{lesson_id}/status",
        json=payload,
        headers=tenant_headers(),
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "confirmed"
    assert data["confirmed_at"] is not None


def test_change_lesson_status_invalid_transition(client, tenant_headers, lesson_payload, availability):
    lesson_id = _create_lesson(client, tenant_headers, lesson_payload)

    response = client.put(
        f"/api/lessons/{lesson_id}/status",
        json={"status": "completed"},
        headers=tenant_headers(),
    )

    assert response.status_code == 422
    assert "Transição" in response.get_json()["detail"]


def test_mark_attendance_and_list(client, tenant_headers, lesson_payload, availability, student_payload):
    lesson_id = _create_lesson(client, tenant_headers, {**lesson_payload, "is_group": True, "max_students": 2})
    client.post(
        f"/api/lessons/{lesson_id}/students",
        json={"student_id": str(student_payload.id)},
        headers=tenant_headers(),
    )

    mark_resp = client.post(
        f"/api/lessons/{lesson_id}/attendance",
        json={
            "student_id": str(student_payload.id),
            "status": "present",
            "marked_by": str(uuid4()),
        },
        headers=tenant_headers(),
    )
    assert mark_resp.status_code == 201

    list_resp = client.get(
        f"/api/lessons/{lesson_id}/attendance",
        headers=tenant_headers(),
    )
    assert list_resp.status_code == 200
    assert len(list_resp.get_json()["items"]) == 1


def test_update_attendance_record(client, tenant_headers, lesson_payload, availability, student_payload):
    lesson_id = _create_lesson(client, tenant_headers, {**lesson_payload, "is_group": True, "max_students": 2})
    client.post(
        f"/api/lessons/{lesson_id}/students",
        json={"student_id": str(student_payload.id)},
        headers=tenant_headers(),
    )

    create_resp = client.post(
        f"/api/lessons/{lesson_id}/attendance",
        json={
            "student_id": str(student_payload.id),
            "status": "present",
            "marked_by": str(uuid4()),
        },
        headers=tenant_headers(),
    )
    attendance_id = create_resp.get_json()["id"]

    update_resp = client.put(
        f"/api/attendance/{attendance_id}",
        json={"status": "late", "marked_by": str(uuid4())},
        headers=tenant_headers(),
    )
    assert update_resp.status_code == 200
    assert update_resp.get_json()["status"] == "late"


def test_bulk_create_lessons_success(client, tenant_headers, course, teacher, room, availability, school):
    payload = {
        "course_id": str(course.id),
        "teacher_id": str(teacher.id),
        "room_id": str(room.id),
        "start_date": "2025-01-06",
        "end_date": "2025-01-20",
        "weekdays": [0],
        "start_time": "10:00:00",
        "duration": 60,
        "is_group": False,
        "max_students": 1,
        "notes": "Recorrência semanal",
        "skip_dates": [],
    }

    response = client.post("/api/lessons/bulk-create", json=payload, headers=tenant_headers())

    assert response.status_code == 201
    data = response.get_json()
    assert data["total_created"] == 3
    assert data["total_skipped"] == 0
    assert len(data["created_ids"]) == 3
    count = db.session.query(Lesson).count()
    assert count == 3


def test_bulk_create_lessons_respects_calendar_blocks(client, tenant_headers, course, teacher, room, availability, school):
    event = AcademicCalendar(
        school_id=school.id,
        title="Feriado Aula",
        description="Bloqueio",
        start_date=date(2025, 1, 6),
        end_date=date(2025, 1, 6),
        type="holiday",
        blocks_scheduling=True,
        is_recurring=False,
        created_by_id=teacher.id,
    )
    db.session.add(event)
    db.session.commit()

    payload = {
        "course_id": str(course.id),
        "teacher_id": str(teacher.id),
        "room_id": str(room.id),
        "start_date": "2025-01-06",
        "end_date": "2025-01-20",
        "weekdays": [0],
        "start_time": "10:00:00",
        "duration": 60,
        "is_group": False,
        "max_students": 1,
        "notes": "Recorrência semanal",
        "skip_dates": [],
    }

    response = client.post("/api/lessons/bulk-create", json=payload, headers=tenant_headers())

    assert response.status_code == 201
    data = response.get_json()
    assert data["total_created"] == 2
    assert data["total_skipped"] == 1
    assert any(skip["reason"] == "calendar_block" for skip in data["skipped"])
