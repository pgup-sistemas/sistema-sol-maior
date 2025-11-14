"""Tests for pedagogical module."""

import pytest
import json
from unittest.mock import patch
from datetime import date, datetime, time

from solmaior_backend.services.pedagogical import (
    LessonService, AttendanceService, HomeworkService, FeedbackService, PedagogicalService
)
from solmaior_backend.api.schemas.pedagogical import (
    LessonCreate, AttendanceCreate, HomeworkCreate, FeedbackCreate
)


class TestLessonService:
    """Test lesson service operations."""

    def test_create_lesson_success(self, db_session, demo_school, demo_teacher, demo_student):
        """Test successful lesson creation."""
        lesson_service = LessonService(db_session)
        
        lesson_data = LessonCreate(
            title="Piano Lesson - Beginner",
            description="Introduction to piano basics",
            teacher_id=demo_teacher.id,
            student_id=demo_student.id,
            scheduled_date=date.today(),
            start_time=time(14, 0),
            end_time=time(15, 0),
            lesson_type="regular"
        )
        
        lesson = lesson_service.create_lesson(lesson_data, demo_school.id)
        
        assert lesson.id is not None
        assert lesson.title == "Piano Lesson - Beginner"
        assert lesson.teacher_id == demo_teacher.id
        assert lesson.student_id == demo_student.id
        assert lesson.school_id == demo_school.id
        assert lesson.status == "scheduled"

    def test_create_lesson_scheduling_conflict(self, db_session, demo_school, demo_teacher, demo_student):
        """Test lesson creation with scheduling conflict."""
        lesson_service = LessonService(db_session)
        
        # Create first lesson
        lesson_data1 = LessonCreate(
            title="First Lesson",
            teacher_id=demo_teacher.id,
            student_id=demo_student.id,
            scheduled_date=date.today(),
            start_time=time(14, 0),
            end_time=time(15, 0)
        )
        
        lesson_service.create_lesson(lesson_data1, demo_school.id)
        
        # Try to create conflicting lesson
        lesson_data2 = LessonCreate(
            title="Conflicting Lesson",
            teacher_id=demo_teacher.id,
            student_id=demo_student.id,
            scheduled_date=date.today(),
            start_time=time(14, 30),  # Overlaps with first lesson
            end_time=time(15, 30)
        )
        
        with pytest.raises(ValueError, match="scheduling conflict"):
            lesson_service.create_lesson(lesson_data2, demo_school.id)

    def test_update_lesson(self, db_session, demo_school, demo_lesson):
        """Test updating lesson information."""
        lesson_service = LessonService(db_session)
        
        update_data = {
            "title": "Updated Lesson Title",
            "description": "Updated description",
            "status": "confirmed"
        }
        
        lesson = lesson_service.update_lesson(demo_lesson.id, update_data)
        
        assert lesson is not None
        assert lesson.title == "Updated Lesson Title"
        assert lesson.description == "Updated description"
        assert lesson.status == "confirmed"

    def test_cancel_lesson(self, db_session, demo_lesson):
        """Test cancelling a lesson."""
        lesson_service = LessonService(db_session)
        
        lesson = lesson_service.cancel_lesson(demo_lesson.id, "Teacher sick")
        
        assert lesson is not None
        assert lesson.status == "cancelled"
        assert lesson.cancellation_reason == "Teacher sick"

    def test_start_lesson(self, db_session, demo_lesson):
        """Test starting a lesson."""
        lesson_service = LessonService(db_session)
        
        lesson = lesson_service.start_lesson(demo_lesson.id)
        
        assert lesson is not None
        assert lesson.status == "in_progress"
        assert lesson.actual_start_time is not None

    def test_complete_lesson(self, db_session, demo_lesson):
        """Test completing a lesson."""
        lesson_service = LessonService(db_session)
        
        # First start the lesson
        lesson_service.start_lesson(demo_lesson.id)
        
        # Then complete it
        lesson = lesson_service.complete_lesson(demo_lesson.id)
        
        assert lesson is not None
        assert lesson.status == "completed"
        assert lesson.actual_end_time is not None

    def test_get_teacher_schedule(self, db_session, demo_school, demo_teacher, demo_lesson):
        """Test getting teacher's schedule."""
        lesson_service = LessonService(db_session)
        
        date_from = date.today()
        date_to = date.today()
        
        lessons = lesson_service.get_teacher_schedule(
            demo_teacher.id, date_from, date_to, demo_school.id
        )
        
        assert len(lessons) >= 1
        assert all(lesson.teacher_id == demo_teacher.id for lesson in lessons)

    def test_get_student_schedule(self, db_session, demo_school, demo_student, demo_lesson):
        """Test getting student's schedule."""
        lesson_service = LessonService(db_session)
        
        date_from = date.today()
        date_to = date.today()
        
        lessons = lesson_service.get_student_schedule(
            demo_student.id, date_from, date_to, demo_school.id
        )
        
        assert len(lessons) >= 1
        assert all(lesson.student_id == demo_student.id for lesson in lessons)

    def test_get_lesson_stats(self, db_session, demo_school, demo_lesson):
        """Test getting lesson statistics."""
        lesson_service = LessonService(db_session)
        
        stats = lesson_service.get_lesson_stats(demo_school.id)
        
        assert stats.total_lessons >= 1
        assert isinstance(stats.completed_lessons, int)
        assert isinstance(stats.cancelled_lessons, int)
        assert isinstance(stats.upcoming_lessons, int)
        assert isinstance(stats.average_duration, float)
        assert isinstance(stats.attendance_rate, float)


class TestAttendanceService:
    """Test attendance service operations."""

    def test_mark_attendance_success(self, db_session, demo_school, demo_lesson, demo_student):
        """Test successful attendance marking."""
        attendance_service = AttendanceService(db_session)
        
        attendance_data = AttendanceCreate(
            lesson_id=demo_lesson.id,
            student_id=demo_student.id,
            status="present",
            check_in_time=datetime.utcnow()
        )
        
        attendance = attendance_service.mark_attendance(
            attendance_data, demo_school.id, demo_school.id
        )
        
        assert attendance.id is not None
        assert attendance.lesson_id == demo_lesson.id
        assert attendance.student_id == demo_student.id
        assert attendance.status == "present"

    def test_update_attendance(self, db_session, demo_attendance):
        """Test updating attendance record."""
        attendance_service = AttendanceService(db_session)
        
        update_data = {
            "status": "late",
            "late_minutes": 5,
            "notes": "Student arrived late"
        }
        
        attendance = attendance_service.update_attendance(demo_attendance.id, update_data)
        
        assert attendance is not None
        assert attendance.status == "late"
        assert attendance.late_minutes == 5
        assert attendance.notes == "Student arrived late"

    def test_get_attendance_by_lesson(self, db_session, demo_lesson, demo_attendance):
        """Test getting attendance by lesson."""
        attendance_service = AttendanceService(db_session)
        
        attendance_records = attendance_service.get_attendance_by_lesson(demo_lesson.id)
        
        assert len(attendance_records) >= 1
        assert all(record.lesson_id == demo_lesson.id for record in attendance_records)

    def test_get_student_attendance(self, db_session, demo_school, demo_student, demo_attendance):
        """Test getting student attendance history."""
        attendance_service = AttendanceService(db_session)
        
        attendance_records, total = attendance_service.get_student_attendance(
            demo_student.id, demo_school.id
        )
        
        assert len(attendance_records) >= 1
        assert total >= 1
        assert all(record.student_id == demo_student.id for record in attendance_records)

    def test_bulk_mark_attendance(self, db_session, demo_school, demo_lesson, demo_student):
        """Test bulk attendance marking."""
        attendance_service = AttendanceService(db_session)
        
        attendance_records = [
            {
                "student_id": demo_student.id,
                "status": "present",
                "check_in_time": datetime.utcnow()
            }
        ]
        
        results = attendance_service.bulk_mark_attendance(
            demo_lesson.id, attendance_records, demo_school.id, demo_school.id
        )
        
        assert len(results) == 1
        assert results[0].status == "present"

    def test_get_attendance_stats(self, db_session, demo_school, demo_student, demo_attendance):
        """Test getting attendance statistics."""
        attendance_service = AttendanceService(db_session)
        
        stats = attendance_service.get_attendance_stats(demo_student.id, demo_school.id)
        
        assert 'total_classes' in stats
        assert 'present' in stats
        assert 'absent' in stats
        assert 'late' in stats
        assert 'excused' in stats
        assert 'attendance_rate' in stats
        assert isinstance(stats['attendance_rate'], float)


class TestHomeworkService:
    """Test homework service operations."""

    def test_create_homework_success(self, db_session, demo_school, demo_lesson, demo_student):
        """Test successful homework creation."""
        homework_service = HomeworkService(db_session)
        
        homework_data = HomeworkCreate(
            lesson_id=demo_lesson.id,
            student_id=demo_student.id,
            title="Practice scales",
            description="Practice C major scale for 10 minutes daily",
            due_date=date.today() + timedelta(days=7),
            priority="normal"
        )
        
        homework = homework_service.create_homework(
            homework_data, demo_school.id, demo_school.id
        )
        
        assert homework.id is not None
        assert homework.lesson_id == demo_lesson.id
        assert homework.student_id == demo_student.id
        assert homework.title == "Practice scales"
        assert homework.status == "assigned"

    def test_submit_homework(self, db_session, demo_homework):
        """Test submitting homework."""
        homework_service = HomeworkService(db_session)
        
        homework = homework_service.submit_homework(
            demo_homework.id, "Completed practice as instructed"
        )
        
        assert homework is not None
        assert homework.status == "submitted"
        assert homework.submitted_at is not None
        assert homework.submission_notes == "Completed practice as instructed"

    def test_grade_homework(self, db_session, demo_homework):
        """Test grading homework."""
        homework_service = HomeworkService(db_session)
        
        # First submit the homework
        homework_service.submit_homework(demo_homework.id)
        
        # Then grade it
        homework = homework_service.grade_homework(
            demo_homework.id, 8.5, "Good practice, needs more consistency"
        )
        
        assert homework is not None
        assert homework.status == "graded"
        assert homework.grade == 8.5
        assert homework.feedback == "Good practice, needs more consistency"
        assert homework.graded_at is not None

    def test_update_homework(self, db_session, demo_homework):
        """Test updating homework assignment."""
        homework_service = HomeworkService(db_session)
        
        update_data = {
            "title": "Updated homework title",
            "priority": "high",
            "due_date": date.today() + timedelta(days=3)
        }
        
        homework = homework_service.update_homework(demo_homework.id, update_data)
        
        assert homework is not None
        assert homework.title == "Updated homework title"
        assert homework.priority == "high"

    def test_get_homework_by_lesson(self, db_session, demo_lesson, demo_homework):
        """Test getting homework by lesson."""
        homework_service = HomeworkService(db_session)
        
        homework_records = homework_service.get_homework_by_lesson(demo_lesson.id)
        
        assert len(homework_records) >= 1
        assert all(record.lesson_id == demo_lesson.id for record in homework_records)

    def test_get_student_homework(self, db_session, demo_school, demo_student, demo_homework):
        """Test getting student homework assignments."""
        homework_service = HomeworkService(db_session)
        
        homework_records, total = homework_service.get_student_homework(
            demo_student.id, demo_school.id
        )
        
        assert len(homework_records) >= 1
        assert total >= 1
        assert all(record.student_id == demo_student.id for record in homework_records)

    def test_bulk_create_homework(self, db_session, demo_school, demo_lesson, demo_student):
        """Test bulk homework creation."""
        homework_service = HomeworkService(db_session)
        
        homework_template = HomeworkCreate(
            title="Practice exercise",
            description="Daily practice routine",
            due_date=date.today() + timedelta(days=5),
            priority="normal"
        )
        
        results = homework_service.bulk_create_homework(
            demo_lesson.id, [demo_student.id], homework_template, demo_school.id, demo_school.id
        )
        
        assert len(results) == 1
        assert results[0].title == "Practice exercise"

    def test_get_homework_stats(self, db_session, demo_school, demo_student, demo_homework):
        """Test getting homework statistics."""
        homework_service = HomeworkService(db_session)
        
        stats = homework_service.get_homework_stats(demo_student.id, demo_school.id)
        
        assert 'total_homework' in stats
        assert 'submitted' in stats
        assert 'graded' in stats
        assert 'completion_rate' in stats
        assert 'average_grade' in stats
        assert isinstance(stats['completion_rate'], float)


class TestFeedbackService:
    """Test feedback service operations."""

    def test_create_feedback_success(self, db_session, demo_school, demo_lesson, demo_student, demo_teacher):
        """Test successful feedback creation."""
        feedback_service = FeedbackService(db_session)
        
        feedback_data = FeedbackCreate(
            lesson_id=demo_lesson.id,
            student_id=demo_student.id,
            teacher_id=demo_teacher.id,
            rating=4,
            performance_rating=4,
            progress_rating=5,
            behavior_rating=4,
            comments="Great progress today! Student showed improvement in scale technique.",
            strengths="Good rhythm and timing",
            improvements="Need to work on finger positioning",
            next_steps="Continue practicing C major scale with focus on curved fingers"
        )
        
        feedback = feedback_service.create_feedback(feedback_data, demo_school.id)
        
        assert feedback.id is not None
        assert feedback.lesson_id == demo_lesson.id
        assert feedback.student_id == demo_student.id
        assert feedback.teacher_id == demo_teacher.id
        assert feedback.rating == 4
        assert feedback.comments is not None

    def test_update_feedback(self, db_session, demo_feedback):
        """Test updating feedback record."""
        feedback_service = FeedbackService(db_session)
        
        update_data = {
            "rating": 5,
            "comments": "Updated comments after further assessment",
            "strengths": "Excellent progress in all areas"
        }
        
        feedback = feedback_service.update_feedback(demo_feedback.id, update_data)
        
        assert feedback is not None
        assert feedback.rating == 5
        assert feedback.comments == "Updated comments after further assessment"

    def test_get_feedback_by_lesson(self, db_session, demo_lesson, demo_feedback):
        """Test getting feedback by lesson."""
        feedback_service = FeedbackService(db_session)
        
        feedback_records = feedback_service.get_feedback_by_lesson(demo_lesson.id)
        
        assert len(feedback_records) >= 1
        assert all(record.lesson_id == demo_lesson.id for record in feedback_records)

    def test_get_student_feedback(self, db_session, demo_school, demo_student, demo_feedback):
        """Test getting student feedback history."""
        feedback_service = FeedbackService(db_session)
        
        feedback_records, total = feedback_service.get_student_feedback(
            demo_student.id, demo_school.id
        )
        
        assert len(feedback_records) >= 1
        assert total >= 1
        assert all(record.student_id == demo_student.id for record in feedback_records)

    def test_get_feedback_stats(self, db_session, demo_school, demo_student, demo_feedback):
        """Test getting feedback statistics."""
        feedback_service = FeedbackService(db_session)
        
        stats = feedback_service.get_feedback_stats(demo_student.id, demo_school.id)
        
        assert 'total_feedback' in stats
        assert 'average_rating' in stats
        assert 'average_performance_rating' in stats
        assert 'average_progress_rating' in stats
        assert 'average_behavior_rating' in stats
        assert isinstance(stats['average_rating'], float)


class TestPedagogicalService:
    """Test combined pedagogical service operations."""

    def test_get_student_progress_stats(self, db_session, demo_school, demo_student, 
                                       demo_lesson, demo_attendance, demo_homework, demo_feedback):
        """Test getting comprehensive student progress statistics."""
        pedagogical_service = PedagogicalService(db_session)
        
        stats = pedagogical_service.get_student_progress_stats(
            demo_student.id, demo_school.id
        )
        
        assert stats.total_lessons >= 1
        assert isinstance(stats.attendance_rate, float)
        assert isinstance(stats.homework_completion_rate, float)
        assert isinstance(stats.average_grade, float)
        assert isinstance(stats.average_feedback_rating, float)


class TestPedagogicalAPI:
    """Test pedagogical module API endpoints."""

    def test_create_lesson_api(self, client, db_session, demo_school, demo_teacher, demo_student):
        """Test lesson creation via API."""
        lesson_data = {
            "title": "API Test Lesson",
            "description": "Test lesson via API",
            "teacher_id": str(demo_teacher.id),
            "student_id": str(demo_student.id),
            "scheduled_date": date.today().isoformat(),
            "start_time": "14:00:00",
            "end_time": "15:00:00",
            "lesson_type": "regular"
        }
        
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    mock_g.current_user_id = demo_school.id
                    
                    response = client.post(
                        '/api/v1/pedagogical/lessons',
                        data=json.dumps(lesson_data),
                        content_type='application/json'
                    )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['title'] == "API Test Lesson"
        assert data['teacher_id'] == str(demo_teacher.id)
        assert data['student_id'] == str(demo_student.id)

    def test_list_lessons_api(self, client, db_session, demo_school, demo_lesson):
        """Test listing lessons via API."""
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    
                    response = client.get('/api/v1/pedagogical/lessons')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'items' in data
        assert 'total' in data
        assert 'page' in data
        assert 'page_size' in data
        assert isinstance(data['items'], list)

    def test_mark_attendance_api(self, client, db_session, demo_school, demo_lesson, demo_student):
        """Test attendance marking via API."""
        attendance_data = {
            "lesson_id": str(demo_lesson.id),
            "student_id": str(demo_student.id),
            "status": "present",
            "check_in_time": datetime.utcnow().isoformat()
        }
        
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    mock_g.current_user_id = demo_school.id
                    
                    response = client.post(
                        '/api/v1/pedagogical/attendance',
                        data=json.dumps(attendance_data),
                        content_type='application/json'
                    )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['status'] == "present"
        assert data['lesson_id'] == str(demo_lesson.id)

    def test_create_homework_api(self, client, db_session, demo_school, demo_lesson, demo_student):
        """Test homework creation via API."""
        homework_data = {
            "lesson_id": str(demo_lesson.id),
            "student_id": str(demo_student.id),
            "title": "API Homework",
            "description": "Test homework via API",
            "due_date": (date.today() + timedelta(days=7)).isoformat(),
            "priority": "normal"
        }
        
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    mock_g.current_user_id = demo_school.id
                    
                    response = client.post(
                        '/api/v1/pedagogical/homework',
                        data=json.dumps(homework_data),
                        content_type='application/json'
                    )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['title'] == "API Homework"
        assert data['status'] == "assigned"

    def test_create_feedback_api(self, client, db_session, demo_school, demo_lesson, 
                                demo_student, demo_teacher):
        """Test feedback creation via API."""
        feedback_data = {
            "lesson_id": str(demo_lesson.id),
            "student_id": str(demo_student.id),
            "teacher_id": str(demo_teacher.id),
            "rating": 5,
            "performance_rating": 5,
            "progress_rating": 5,
            "behavior_rating": 5,
            "comments": "Excellent performance in API test!"
        }
        
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    
                    response = client.post(
                        '/api/v1/pedagogical/feedback',
                        data=json.dumps(feedback_data),
                        content_type='application/json'
                    )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['rating'] == 5
        assert data['comments'] == "Excellent performance in API test!"

    def test_get_lesson_stats_api(self, client, db_session, demo_school):
        """Test getting lesson statistics via API."""
        # Mock authentication and tenant context
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_permissions'):
                with patch('flask.g') as mock_g:
                    mock_g.current_school_id = demo_school.id
                    
                    response = client.get('/api/v1/pedagogical/lessons/stats')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'total_lessons' in data
        assert 'completed_lessons' in data
        assert 'attendance_rate' in data

    def test_cross_tenant_lesson_access_denied(self, client, db_session, demo_lesson):
        """Test that cross-tenant lesson access is denied."""
        other_school_id = "00000000-0000-0000-0000-000000000000"
        
        # Mock authentication with different tenant
        with patch('solmaior_backend.middleware.auth.AuthMiddleware.require_auth'):
            with patch('flask.g') as mock_g:
                mock_g.current_school_id = other_school_id
                
                response = client.get(f'/api/v1/pedagogical/lessons/{demo_lesson.id}')
        
        assert response.status_code == 403
        data = json.loads(response.data)
        assert 'cross-tenant access not allowed' in data['error'].lower()


# Import needed for test
from datetime import timedelta
