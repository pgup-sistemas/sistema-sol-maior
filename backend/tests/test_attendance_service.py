"""Unit tests for AttendanceService."""

from __future__ import annotations

from datetime import date, time
from uuid import uuid4

import pytest

from solmaior_backend.db.models.core import Course, Lesson, LessonStudent, Room, Student, Teacher
from solmaior_backend.extensions import db
from solmaior_backend.services.attendance import AttendanceService
from solmaior_backend.services.exceptions import ValidationError

LESSON_DATE = date(2025, 1, 6)


@pytest.fixture
def attendance_service(tenant_context):
    return AttendanceService()


@pytest.fixture
def teacher(school):
    record = Teacher(
        school_id=school.id,
        name="Professor",
        contract_type="freelance",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def course(school):
    record = Course(
        school_id=school.id,
        name="Piano",
        instrument="piano",
        level="beginner",
        lesson_duration=60,
        group_allowed=True,
        max_group_size=5,
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def room(school):
    record = Room(
        school_id=school.id,
        name="Sala",
        code="S1",
        capacity=4,
        is_available=True,
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def lesson(school, teacher, course, room):
    record = Lesson(
        school_id=school.id,
        teacher_id=teacher.id,
        course_id=course.id,
        room_id=room.id,
        date=LESSON_DATE,
        start_time=time(10, 0),
        end_time=time(11, 0),
        duration=60,
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def student(school):
    record = Student(
        school_id=school.id,
        name="Aluno",
        date_of_birth=date(2010, 1, 1),
        status="active",
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def enrollment(lesson, student):
    record = LessonStudent(
        lesson_id=lesson.id,
        student_id=student.id,
        enrollment_status="enrolled",
    )
    db.session.add(record)
    db.session.commit()
    return record


def test_mark_attendance_success(attendance_service, lesson, student, enrollment):
    record = attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": student.id,
            "status": "present",
            "marked_by": uuid4(),
        },
    )

    assert record.status == "present"
    assert record.lesson_id == lesson.id
    assert record.student_id == student.id


def test_mark_attendance_requires_enrollment(attendance_service, lesson, student):
    with pytest.raises(ValidationError):
        attendance_service.mark_attendance(
            lesson.id,
            {
                "student_id": student.id,
                "status": "absent",
                "marked_by": uuid4(),
            },
        )


def test_update_attendance_respects_status(attendance_service, lesson, student, enrollment):
    record = attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": student.id,
            "status": "present",
            "marked_by": uuid4(),
        },
    )

    updated = attendance_service.update_attendance(
        record.id,
        {
            "status": "justified",
            "justification": "Aluno com atestado",
            "marked_by": str(uuid4()),
        },
    )

    assert updated.status == "justified"
    assert updated.justification == "Aluno com atestado"


def test_update_attendance_prevents_after_completion(attendance_service, lesson, student, enrollment):
    lesson.status = "completed"
    db.session.commit()
    record = attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": student.id,
            "status": "present",
            "marked_by": uuid4(),
        },
    )

    with pytest.raises(ValidationError):
        attendance_service.update_attendance(record.id, {"status": "absent"})


def test_list_attendance_filters(attendance_service, lesson, student, enrollment):
    attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": student.id,
            "status": "present",
            "marked_by": uuid4(),
        },
    )

    results = attendance_service.list_attendance(lesson_id=lesson.id)

    assert len(results) == 1
    assert results[0].lesson_id == lesson.id


def test_attendance_report_default_grouping(attendance_service, lesson, student, enrollment, school):
    attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": student.id,
            "status": "present",
            "marked_by": uuid4(),
        },
    )

    second_student = Student(
        school_id=school.id,
        name="Aluno 2",
        date_of_birth=date(2011, 1, 1),
        status="active",
    )
    db.session.add(second_student)
    db.session.commit()

    db.session.add(
        LessonStudent(
            lesson_id=lesson.id,
            student_id=second_student.id,
            enrollment_status="enrolled",
        )
    )
    db.session.commit()

    attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": second_student.id,
            "status": "absent",
            "marked_by": uuid4(),
        },
    )

    report = attendance_service.attendance_report(start_date=LESSON_DATE, end_date=LESSON_DATE)

    grouped_by_status = {item["group"]["status"]: item["totals"] for item in report}
    assert grouped_by_status["present"]["total"] == 1
    assert grouped_by_status["present"]["present"] == 1
    assert grouped_by_status["absent"]["total"] == 1
    assert grouped_by_status["absent"]["absent"] == 1


def test_attendance_report_custom_grouping(attendance_service, lesson, student, enrollment, school):
    attendance_service.mark_attendance(
        lesson.id,
        {
            "student_id": student.id,
            "status": "late",
            "marked_by": uuid4(),
        },
    )

    report = attendance_service.attendance_report(
        group_by=["student", "date"],
        start_date=LESSON_DATE,
        end_date=LESSON_DATE,
    )

    assert len(report) == 1
    item = report[0]
    assert item["group"]["student_id"] == student.id
    assert item["group"]["lesson_date"] == LESSON_DATE
    assert item["totals"]["late"] == 1
