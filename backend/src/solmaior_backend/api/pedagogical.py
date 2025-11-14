"""Pedagogical module API blueprint following SolMaior SPEC."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, g
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date, datetime

from solmaior_backend.extensions import db
from solmaior_backend.services.pedagogical import (
    LessonService, AttendanceService, HomeworkService, FeedbackService, PedagogicalService
)
from solmaior_backend.middleware.auth import AuthMiddleware

def get_db_session():
    """Get database session from Flask-SQLAlchemy extension."""
    return db.session
from solmaior_backend.middleware.tenant import TenantMiddleware, require_tenant_ownership
from solmaior_backend.api.schemas.pedagogical import (
    LessonCreate, LessonUpdate, LessonResponse, LessonWithDetails, LessonListResponse,
    AttendanceCreate, AttendanceUpdate, AttendanceResponse, AttendanceListResponse,
    HomeworkCreate, HomeworkUpdate, HomeworkResponse, HomeworkWithDetails, HomeworkListResponse,
    FeedbackCreate, FeedbackUpdate, FeedbackResponse, FeedbackWithDetails, FeedbackListResponse,
    LessonSearchRequest, AttendanceSearchRequest, HomeworkSearchRequest, FeedbackSearchRequest,
    BulkAttendanceCreate, BulkHomeworkCreate,
    LessonStats, StudentProgressStats
)
from solmaior_backend.db.models.core import Lesson, Attendance, Homework, Feedback

# Create blueprint
pedagogical_bp = Blueprint('pedagogical', __name__, url_prefix='/api/v1/pedagogical')

# Initialize middleware
auth_middleware = AuthMiddleware(get_db_session)
tenant_middleware = TenantMiddleware(get_db_session)


# Lesson endpoints
@pedagogical_bp.route('/lessons', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.create'])
def create_lesson():
    """Create new lesson."""
    try:
        data = request.get_json()
        lesson_data = LessonCreate(**data)
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lesson = lesson_service.create_lesson(lesson_data, g.current_school_id)
        
        return jsonify(LessonResponse.model_validate(lesson).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create lesson'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.read'])
def list_lessons():
    """List lessons with optional filters."""
    try:
        # Parse filters
        filters_data = {
            'query': request.args.get('query'),
            'teacher_id': request.args.get('teacher_id'),
            'student_id': request.args.get('student_id'),
            'course_id': request.args.get('course_id'),
            'status': request.args.get('status'),
            'lesson_type': request.args.get('lesson_type'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        # Remove None values
        filters_data = {k: v for k, v in filters_data.items() if v is not None}
        
        # Convert date strings
        if 'date_from' in filters_data:
            filters_data['date_from'] = datetime.strptime(filters_data['date_from'], '%Y-%m-%d').date()
        if 'date_to' in filters_data:
            filters_data['date_to'] = datetime.strptime(filters_data['date_to'], '%Y-%m-%d').date()
        
        # Convert UUID strings
        for uuid_field in ['teacher_id', 'student_id', 'course_id']:
            if uuid_field in filters_data:
                filters_data[uuid_field] = str(filters_data[uuid_field])
        
        filters = LessonSearchRequest(**filters_data)
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lessons, total = lesson_service.get_lessons_by_school(
            g.current_school_id, filters, filters.page, filters.page_size
        )
        
        return jsonify(LessonListResponse(
            items=[LessonResponse.model_validate(lesson) for lesson in lessons],
            total=total,
            page=filters.page,
            page_size=filters.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to list lessons'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/search', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.read'])
def search_lessons():
    """Search lessons with advanced filters."""
    try:
        data = request.get_json()
        search_request = LessonSearchRequest(**data)
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lessons, total = lesson_service.get_lessons_by_school(
            g.current_school_id, search_request, search_request.page, search_request.page_size
        )
        
        return jsonify(LessonListResponse(
            items=[LessonResponse.model_validate(lesson) for lesson in lessons],
            total=total,
            page=search_request.page,
            page_size=search_request.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to search lessons'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>', methods=['GET'])
@auth_middleware.require_auth
@require_tenant_ownership(Lesson)
def get_lesson(lesson_id: str):
    """Get lesson by ID with details."""
    try:
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lesson = lesson_service.get_lesson_by_id(lesson_id)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        # Build detailed response
        response_data = LessonWithDetails.model_validate(lesson).model_dump()
        response_data.update({
            'teacher': {
                'id': str(lesson.teacher.id),
                'name': lesson.teacher.name,
                'email': lesson.teacher.email
            } if lesson.teacher else None,
            'student': {
                'id': str(lesson.student.id),
                'name': lesson.student.name,
                'email': lesson.student.email
            } if lesson.student else None,
            'course': {
                'id': str(lesson.course.id),
                'name': lesson.course.name
            } if lesson.course else None,
            'room': {
                'id': str(lesson.room.id),
                'name': lesson.room.name,
                'capacity': lesson.room.capacity
            } if lesson.room else None
        })
        
        return jsonify(response_data), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get lesson'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(Lesson)
def update_lesson(lesson_id: str):
    """Update lesson information."""
    try:
        data = request.get_json()
        update_data = LessonUpdate(**data)
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lesson = lesson_service.update_lesson(lesson_id, update_data)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        return jsonify(LessonResponse.model_validate(lesson).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update lesson'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>/cancel', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.update'])
@require_tenant_ownership(Lesson)
def cancel_lesson(lesson_id: str):
    """Cancel a lesson."""
    try:
        data = request.get_json() or {}
        reason = data.get('reason')
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lesson = lesson_service.cancel_lesson(lesson_id, reason)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        return jsonify(LessonResponse.model_validate(lesson).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to cancel lesson'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>/start', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.update'])
@require_tenant_ownership(Lesson)
def start_lesson(lesson_id: str):
    """Mark lesson as in progress."""
    try:
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lesson = lesson_service.start_lesson(lesson_id)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        return jsonify(LessonResponse.model_validate(lesson).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to start lesson'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>/complete', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.update'])
@require_tenant_ownership(Lesson)
def complete_lesson(lesson_id: str):
    """Mark lesson as completed."""
    try:
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lesson = lesson_service.complete_lesson(lesson_id)
        if not lesson:
            return jsonify({'error': 'Lesson not found'}), 404
        
        return jsonify(LessonResponse.model_validate(lesson).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to complete lesson'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/teachers/<teacher_id>/schedule', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.read'])
def get_teacher_schedule(teacher_id: str):
    """Get teacher's schedule for a date range."""
    try:
        date_from = datetime.strptime(request.args.get('date_from'), '%Y-%m-%d').date()
        date_to = datetime.strptime(request.args.get('date_to'), '%Y-%m-%d').date()
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lessons = lesson_service.get_teacher_schedule(
            teacher_id, date_from, date_to, g.current_school_id
        )
        
        return jsonify({
            'lessons': [LessonResponse.model_validate(lesson).model_dump() for lesson in lessons]
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get teacher schedule'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/students/<student_id>/schedule', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.read'])
def get_student_schedule(student_id: str):
    """Get student's schedule for a date range."""
    try:
        date_from = datetime.strptime(request.args.get('date_from'), '%Y-%m-%d').date()
        date_to = datetime.strptime(request.args.get('date_to'), '%Y-%m-%d').date()
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        lessons = lesson_service.get_student_schedule(
            student_id, date_from, date_to, g.current_school_id
        )
        
        return jsonify({
            'lessons': [LessonResponse.model_validate(lesson).model_dump() for lesson in lessons]
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get student schedule'}), 500
    finally:
        db.close()


# Attendance endpoints
@pedagogical_bp.route('/attendance', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['attendance.mark'])
def mark_attendance():
    """Mark attendance for a lesson."""
    try:
        data = request.get_json()
        attendance_data = AttendanceCreate(**data)
        
        db = get_db_session()
        attendance_service = AttendanceService(db)
        
        attendance = attendance_service.mark_attendance(
            attendance_data, g.current_school_id, g.current_user_id
        )
        
        return jsonify(AttendanceResponse.model_validate(attendance).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to mark attendance'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/attendance/bulk', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['attendance.mark'])
def bulk_mark_attendance():
    """Mark attendance for multiple students."""
    try:
        data = request.get_json()
        bulk_data = BulkAttendanceCreate(**data)
        
        db = get_db_session()
        attendance_service = AttendanceService(db)
        
        attendance_records = attendance_service.bulk_mark_attendance(
            bulk_data.lesson_id, bulk_data.attendance_records,
            g.current_school_id, g.current_user_id
        )
        
        return jsonify({
            'attendance': [AttendanceResponse.model_validate(record).model_dump() 
                          for record in attendance_records]
        }), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to mark bulk attendance'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/attendance/<attendance_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(Attendance)
def update_attendance(attendance_id: str):
    """Update attendance record."""
    try:
        data = request.get_json()
        update_data = AttendanceUpdate(**data)
        
        db = get_db_session()
        attendance_service = AttendanceService(db)
        
        attendance = attendance_service.update_attendance(attendance_id, update_data)
        if not attendance:
            return jsonify({'error': 'Attendance not found'}), 404
        
        return jsonify(AttendanceResponse.model_validate(attendance).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update attendance'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>/attendance', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['attendance.read'])
def get_lesson_attendance(lesson_id: str):
    """Get all attendance records for a lesson."""
    try:
        db = get_db_session()
        attendance_service = AttendanceService(db)
        
        attendance_records = attendance_service.get_attendance_by_lesson(lesson_id)
        
        return jsonify({
            'attendance': [AttendanceResponse.model_validate(record).model_dump() 
                          for record in attendance_records]
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get lesson attendance'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/students/<student_id>/attendance', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['attendance.read'])
def get_student_attendance(student_id: str):
    """Get student attendance history."""
    try:
        # Parse filters
        filters_data = {
            'lesson_id': request.args.get('lesson_id'),
            'status': request.args.get('status'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        # Remove None values
        filters_data = {k: v for k, v in filters_data.items() if v is not None}
        
        # Convert date strings
        if 'date_from' in filters_data:
            filters_data['date_from'] = datetime.strptime(filters_data['date_from'], '%Y-%m-%d').date()
        if 'date_to' in filters_data:
            filters_data['date_to'] = datetime.strptime(filters_data['date_to'], '%Y-%m-%d').date()
        
        # Convert UUID strings
        if 'lesson_id' in filters_data:
            filters_data['lesson_id'] = str(filters_data['lesson_id'])
        
        filters = AttendanceSearchRequest(**filters_data)
        
        db = get_db_session()
        attendance_service = AttendanceService(db)
        
        attendance_records, total = attendance_service.get_student_attendance(
            student_id, g.current_school_id, filters, filters.page, filters.page_size
        )
        
        return jsonify(AttendanceListResponse(
            items=[AttendanceResponse.model_validate(record) for record in attendance_records],
            total=total,
            page=filters.page,
            page_size=filters.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get student attendance'}), 500
    finally:
        db.close()


# Homework endpoints
@pedagogical_bp.route('/homework', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['homework.create'])
def create_homework():
    """Create new homework assignment."""
    try:
        data = request.get_json()
        homework_data = HomeworkCreate(**data)
        
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework = homework_service.create_homework(
            homework_data, g.current_school_id, g.current_user_id
        )
        
        return jsonify(HomeworkResponse.model_validate(homework).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create homework'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/homework/bulk', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['homework.create'])
def bulk_create_homework():
    """Create homework for multiple students."""
    try:
        data = request.get_json()
        bulk_data = BulkHomeworkCreate(**data)
        
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework_records = homework_service.bulk_create_homework(
            bulk_data.lesson_id, bulk_data.student_ids, bulk_data.homework_data,
            g.current_school_id, g.current_user_id
        )
        
        return jsonify({
            'homework': [HomeworkResponse.model_validate(record).model_dump() 
                        for record in homework_records]
        }), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create bulk homework'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/homework/<homework_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(Homework)
def update_homework(homework_id: str):
    """Update homework assignment."""
    try:
        data = request.get_json()
        update_data = HomeworkUpdate(**data)
        
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework = homework_service.update_homework(homework_id, update_data)
        if not homework:
            return jsonify({'error': 'Homework not found'}), 404
        
        return jsonify(HomeworkResponse.model_validate(homework).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update homework'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/homework/<homework_id>/submit', methods=['POST'])
@auth_middleware.require_auth
@require_tenant_ownership(Homework)
def submit_homework(homework_id: str):
    """Submit homework assignment."""
    try:
        data = request.get_json() or {}
        submission_notes = data.get('submission_notes')
        
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework = homework_service.submit_homework(homework_id, submission_notes)
        if not homework:
            return jsonify({'error': 'Homework not found'}), 404
        
        return jsonify(HomeworkResponse.model_validate(homework).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to submit homework'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/homework/<homework_id>/grade', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['homework.grade'])
@require_tenant_ownership(Homework)
def grade_homework(homework_id: str):
    """Grade homework assignment."""
    try:
        data = request.get_json()
        grade = data.get('grade')
        feedback = data.get('feedback')
        
        if not grade:
            return jsonify({'error': 'Grade is required'}), 400
        
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework = homework_service.grade_homework(homework_id, grade, feedback)
        if not homework:
            return jsonify({'error': 'Homework not found'}), 404
        
        return jsonify(HomeworkResponse.model_validate(homework).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to grade homework'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>/homework', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['homework.read'])
def get_lesson_homework(lesson_id: str):
    """Get all homework for a lesson."""
    try:
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework_records = homework_service.get_homework_by_lesson(lesson_id)
        
        return jsonify({
            'homework': [HomeworkResponse.model_validate(record).model_dump() 
                        for record in homework_records]
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get lesson homework'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/students/<student_id>/homework', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['homework.read'])
def get_student_homework(student_id: str):
    """Get student homework assignments."""
    try:
        # Parse filters
        filters_data = {
            'lesson_id': request.args.get('lesson_id'),
            'status': request.args.get('status'),
            'priority': request.args.get('priority'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        # Remove None values
        filters_data = {k: v for k, v in filters_data.items() if v is not None}
        
        # Convert date strings
        if 'date_from' in filters_data:
            filters_data['date_from'] = datetime.strptime(filters_data['date_from'], '%Y-%m-%d').date()
        if 'date_to' in filters_data:
            filters_data['date_to'] = datetime.strptime(filters_data['date_to'], '%Y-%m-%d').date()
        
        # Convert UUID strings
        if 'lesson_id' in filters_data:
            filters_data['lesson_id'] = str(filters_data['lesson_id'])
        
        filters = HomeworkSearchRequest(**filters_data)
        
        db = get_db_session()
        homework_service = HomeworkService(db)
        
        homework_records, total = homework_service.get_student_homework(
            student_id, g.current_school_id, filters, filters.page, filters.page_size
        )
        
        return jsonify(HomeworkListResponse(
            items=[HomeworkResponse.model_validate(record) for record in homework_records],
            total=total,
            page=filters.page,
            page_size=filters.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get student homework'}), 500
    finally:
        db.close()


# Feedback endpoints
@pedagogical_bp.route('/feedback', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['feedback.create'])
def create_feedback():
    """Create new feedback."""
    try:
        data = request.get_json()
        feedback_data = FeedbackCreate(**data)
        
        db = get_db_session()
        feedback_service = FeedbackService(db)
        
        feedback = feedback_service.create_feedback(feedback_data, g.current_school_id)
        
        return jsonify(FeedbackResponse.model_validate(feedback).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create feedback'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/feedback/<feedback_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(Feedback)
def update_feedback(feedback_id: str):
    """Update feedback record."""
    try:
        data = request.get_json()
        update_data = FeedbackUpdate(**data)
        
        db = get_db_session()
        feedback_service = FeedbackService(db)
        
        feedback = feedback_service.update_feedback(feedback_id, update_data)
        if not feedback:
            return jsonify({'error': 'Feedback not found'}), 404
        
        return jsonify(FeedbackResponse.model_validate(feedback).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update feedback'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/lessons/<lesson_id>/feedback', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['feedback.read'])
def get_lesson_feedback(lesson_id: str):
    """Get all feedback for a lesson."""
    try:
        db = get_db_session()
        feedback_service = FeedbackService(db)
        
        feedback_records = feedback_service.get_feedback_by_lesson(lesson_id)
        
        return jsonify({
            'feedback': [FeedbackResponse.model_validate(record).model_dump() 
                        for record in feedback_records]
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get lesson feedback'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/students/<student_id>/feedback', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['feedback.read'])
def get_student_feedback(student_id: str):
    """Get student feedback history."""
    try:
        # Parse filters
        filters_data = {
            'teacher_id': request.args.get('teacher_id'),
            'lesson_id': request.args.get('lesson_id'),
            'rating_min': request.args.get('rating_min'),
            'rating_max': request.args.get('rating_max'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        # Remove None values
        filters_data = {k: v for k, v in filters_data.items() if v is not None}
        
        # Convert date strings
        if 'date_from' in filters_data:
            filters_data['date_from'] = datetime.strptime(filters_data['date_from'], '%Y-%m-%d').date()
        if 'date_to' in filters_data:
            filters_data['date_to'] = datetime.strptime(filters_data['date_to'], '%Y-%m-%d').date()
        
        # Convert UUID strings
        for uuid_field in ['teacher_id', 'lesson_id']:
            if uuid_field in filters_data:
                filters_data[uuid_field] = str(filters_data[uuid_field])
        
        # Convert rating strings
        for rating_field in ['rating_min', 'rating_max']:
            if rating_field in filters_data:
                filters_data[rating_field] = int(filters_data[rating_field])
        
        filters = FeedbackSearchRequest(**filters_data)
        
        db = get_db_session()
        feedback_service = FeedbackService(db)
        
        feedback_records, total = feedback_service.get_student_feedback(
            student_id, g.current_school_id, filters, filters.page, filters.page_size
        )
        
        return jsonify(FeedbackListResponse(
            items=[FeedbackResponse.model_validate(record) for record in feedback_records],
            total=total,
            page=filters.page,
            page_size=filters.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get student feedback'}), 500
    finally:
        db.close()


# Statistics endpoints
@pedagogical_bp.route('/lessons/stats', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['lessons.read'])
def get_lesson_stats():
    """Get lesson statistics for the school."""
    try:
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        if date_from:
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if date_to:
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        
        db = get_db_session()
        lesson_service = LessonService(db)
        
        stats = lesson_service.get_lesson_stats(g.current_school_id, date_from, date_to)
        
        return jsonify(LessonStats.model_validate(stats).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get lesson stats'}), 500
    finally:
        db.close()


@pedagogical_bp.route('/students/<student_id>/progress-stats', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.read'])
def get_student_progress_stats(student_id: str):
    """Get comprehensive student progress statistics."""
    try:
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        if date_from:
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        if date_to:
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        
        db = get_db_session()
        pedagogical_service = PedagogicalService(db)
        
        stats = pedagogical_service.get_student_progress_stats(
            student_id, g.current_school_id, date_from, date_to
        )
        
        return jsonify(StudentProgressStats.model_validate(stats).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get student progress stats'}), 500
    finally:
        db.close()


# Error handlers
@pedagogical_bp.errorhandler(400)
def bad_request(error):
    """Handle bad request errors."""
    return jsonify({'error': 'Bad request'}), 400


@pedagogical_bp.errorhandler(401)
def unauthorized(error):
    """Handle unauthorized errors."""
    return jsonify({'error': 'Unauthorized'}), 401


@pedagogical_bp.errorhandler(403)
def forbidden(error):
    """Handle forbidden errors."""
    return jsonify({'error': 'Forbidden'}), 403


@pedagogical_bp.errorhandler(404)
def not_found(error):
    """Handle not found errors."""
    return jsonify({'error': 'Not found'}), 404


@pedagogical_bp.errorhandler(500)
def internal_error(error):
    """Handle internal server errors."""
    return jsonify({'error': 'Internal server error'}), 500
