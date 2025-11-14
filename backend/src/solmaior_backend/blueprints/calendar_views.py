from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.calendar import CalendarService
from solmaior_backend.db.models.core import Teacher, Room


calendar_views = Blueprint("calendar_views", __name__, url_prefix="/calendar")


@calendar_views.route("/")
@login_required
def index():
    """Calendar main view."""
    teachers = (
        db.session.query(Teacher)
        .filter(
            Teacher.school_id == current_user.school_id,
            Teacher.is_active.is_(True),
        )
        .order_by(Teacher.name.asc())
        .all()
    )
    rooms = (
        db.session.query(Room)
        .filter(Room.school_id == current_user.school_id)
        .order_by(Room.name.asc())
        .all()
    )
    return render_template(
        "calendar/index.html",
        use_calendar=True,
        teachers=teachers,
        rooms=rooms,
    )


@calendar_views.route("/events", methods=["GET"])
@login_required
def get_events():
    """Get events for calendar display."""
    start = request.args.get('start')
    end = request.args.get('end')
    teacher_id = request.args.get('teacher_id')
    room_id = request.args.get('room_id')

    from datetime import datetime
    start_date = datetime.fromisoformat(start) if start else None
    end_date = datetime.fromisoformat(end) if end else None

    service = CalendarService(db.session)
    events = service.get_events_for_user(
        current_user.id,
        current_user.school_id,
        start_date,
        end_date,
        teacher_id=teacher_id,
        room_id=room_id,
    )

    return jsonify(events)


@calendar_views.route("/events", methods=["POST"])
@login_required
def create_event():
    """Create new calendar event."""
    data = request.get_json()

    service = CalendarService(db.session)
    event = service.create_event(data, current_user.school_id, current_user.id)

    return jsonify({
        'id': str(event.id),
        'title': event.title,
        'start': event.start_time.isoformat(),
        'end': event.end_time.isoformat(),
        'backgroundColor': event.color_hex,
    })


@calendar_views.route("/events/<event_id>", methods=["PUT"])
@login_required
def update_event(event_id):
    """Update calendar event."""
    data = request.get_json()

    service = CalendarService(db.session)
    event = service.update_event(event_id, data, current_user.school_id)

    if not event:
        return jsonify({'error': 'Event not found'}), 404

    return jsonify({
        'id': str(event.id),
        'title': event.title,
        'start': event.start_time.isoformat(),
        'end': event.end_time.isoformat(),
        'backgroundColor': event.color_hex,
    })


@calendar_views.route("/events/<event_id>", methods=["DELETE"])
@login_required
def delete_event(event_id):
    """Delete calendar event."""
    service = CalendarService(db.session)
    success = service.delete_event(event_id, current_user.school_id)

    if not success:
        return jsonify({'error': 'Event not found'}), 404

    return jsonify({'message': 'Event deleted'})


@calendar_views.route("/student/<student_id>/events", methods=["GET"])
@login_required
def get_student_events(student_id):
    """Get events for a specific student (for student portal calendar)."""
    # Verify access permissions
    if current_user.role not in ['student', 'guardian', 'admin', 'secretary', 'teacher']:
        return jsonify({'error': 'Access denied'}), 403

    # Check if user has access to this student
    if current_user.role == 'student':
        if not hasattr(current_user, 'student') or str(current_user.student.id) != student_id:
            return jsonify({'error': 'Access denied'}), 403
    elif current_user.role == 'guardian':
        from solmaior_backend.db.models.core import StudentGuardian
        student_guardian = db.session.query(StudentGuardian).filter(
            StudentGuardian.guardian_id == current_user.guardian.id,
            StudentGuardian.student_id == student_id
        ).first()
        if not student_guardian:
            return jsonify({'error': 'Access denied'}), 403

    start = request.args.get('start')
    end = request.args.get('end')

    from datetime import datetime
    start_date = datetime.fromisoformat(start) if start else None
    end_date = datetime.fromisoformat(end) if end else None

    service = CalendarService(db.session)
    events = service.get_student_lesson_events(
        student_id,
        current_user.school_id,
        start_date,
        end_date
    )

    return jsonify(events)
