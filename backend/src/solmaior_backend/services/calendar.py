from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from solmaior_backend.db.models.extended import CalendarEvent
from solmaior_backend.db.models.core import Lesson
from solmaior_backend.api.schemas.schedule import (
    CalendarEventCreate,
    CalendarEventUpdate,
)
from solmaior_backend.services.schedule import CalendarEventService


class CalendarService:
    """Service for calendar and scheduling operations."""

    def __init__(self, db: Session):
        self.db = db
        self._event_service = CalendarEventService(db)

    def get_events_for_user(
        self,
        user_id,
        school_id,
        start_date=None,
        end_date=None,
        teacher_id: str | None = None,
        room_id: str | None = None,
    ):
        """Get calendar events for a user within date range."""
        try:
            teacher_filter = None
            room_filter = None

            if teacher_id:
                try:
                    teacher_filter = UUID(str(teacher_id))
                except (ValueError, TypeError):
                    teacher_filter = None

            if room_id:
                try:
                    room_filter = UUID(str(room_id))
                except (ValueError, TypeError):
                    room_filter = None

            # Get calendar events
            events_query = select(CalendarEvent).where(
                CalendarEvent.school_id == school_id
            )

            # Filter by date range if provided
            if start_date:
                events_query = events_query.where(CalendarEvent.start_time >= start_date)
            if end_date:
                events_query = events_query.where(CalendarEvent.start_time <= end_date)

            if teacher_filter:
                events_query = events_query.where(CalendarEvent.teacher_id == teacher_filter)

            if room_filter:
                events_query = events_query.where(CalendarEvent.room_id == room_filter)

            if not teacher_filter and not room_filter:
                # Include events where user is participant or creator
                events_query = events_query.where(
                    (CalendarEvent.created_by_id == user_id)
                    | (CalendarEvent.teacher_id == user_id)
                    | (CalendarEvent.student_id == user_id)
                )

            events = self.db.execute(events_query).scalars().all()

            # Get lessons for this user (as teacher)
            lessons_query = select(Lesson).where(
                Lesson.school_id == school_id
            )

            if start_date:
                lessons_query = lessons_query.where(Lesson.date >= start_date.date())
            if end_date:
                lessons_query = lessons_query.where(Lesson.date <= end_date.date())

            if teacher_filter:
                lessons_query = lessons_query.where(Lesson.teacher_id == teacher_filter)
            elif not room_filter:
                lessons_query = lessons_query.where(Lesson.teacher_id == user_id)

            if room_filter:
                lessons_query = lessons_query.where(Lesson.room_id == room_filter)

            lessons = self.db.execute(lessons_query).scalars().all()

            # Convert to calendar event format
            calendar_events = []

            # Process calendar events
            for event in events:
                try:
                    event_data = {
                        "id": str(event.id),
                        "title": event.title or "Evento sem título",
                        "start": event.start_time.isoformat() if event.start_time else None,
                        "end": event.end_time.isoformat() if event.end_time else None,
                        "backgroundColor": event.color_hex or "#3b82f6",
                        "extendedProps": {
                            "type": "event",
                            "event_type": event.event_type.value if hasattr(event.event_type, "value") else str(event.event_type or "event"),
                            "status": event.status.value if hasattr(event.status, "value") else str(event.status or "scheduled"),
                            "description": event.description or "",
                            "location": event.location or "",
                            "teacher_id": str(event.teacher_id) if event.teacher_id else None,
                            "student_id": str(event.student_id) if event.student_id else None,
                            "course_id": str(event.course_id) if event.course_id else None,
                            "room_id": str(event.room_id) if event.room_id else None,
                            "timezone": event.timezone or "America/Sao_Paulo",
                            "is_all_day": event.is_all_day or False,
                            "is_recurring": event.is_recurring or False,
                        },
                    }

                    # Only add if we have valid start/end times
                    if event_data["start"] and event_data["end"]:
                        calendar_events.append(event_data)

                except Exception as e:
                    print(f"Error processing event {event.id}: {e}")
                    continue

            # Process lessons
            for lesson in lessons:
                try:
                    # Safely get related data
                    course_name = "Curso indefinido"
                    if hasattr(lesson, 'course') and lesson.course:
                        course_name = lesson.course.name or "Curso indefinido"

                    room_name = "Sala não definida"
                    if hasattr(lesson, 'room') and lesson.room:
                        room_name = lesson.room.name or "Sala não definida"

                    lesson_data = {
                        "id": f"lesson_{lesson.id}",
                        "title": f"📚 {course_name}",
                        "start": f"{lesson.date}T{lesson.start_time}" if lesson.date and lesson.start_time else None,
                        "end": f"{lesson.date}T{lesson.end_time}" if lesson.date and lesson.end_time else None,
                        "backgroundColor": "#10B981",
                        "extendedProps": {
                            "type": "lesson",
                            "course_name": course_name,
                            "room_name": room_name,
                            "max_students": lesson.max_students or 1,
                            "status": lesson.status or "scheduled",
                            "notes": lesson.notes or "",
                        },
                    }

                    # Only add if we have valid start/end times
                    if lesson_data["start"] and lesson_data["end"]:
                        calendar_events.append(lesson_data)

                except Exception as e:
                    print(f"Error processing lesson {lesson.id}: {e}")
                    continue

            return calendar_events

        except Exception as e:
            print(f"Error getting events for user {user_id}: {e}")
            return []

    def create_event(self, event_data, school_id, created_by):
        """Create new calendar event."""
        try:
            # Ensure required fields have defaults
            event_data.setdefault('timezone', 'America/Sao_Paulo')
            event_data.setdefault('is_all_day', False)
            event_data.setdefault('is_recurring', False)
            event_data.setdefault('color_hex', '#3b82f6')

            validated = CalendarEventCreate(**event_data)
            return self._event_service.create_event(validated, school_id, created_by)
        except Exception as e:
            print(f"Error creating calendar event: {e}")
            raise

    def update_event(self, event_id, update_data, school_id):
        """Update calendar event."""
        validated = CalendarEventUpdate(**update_data)
        return self._event_service.update_calendar_event(
            event_id,
            validated.dict(exclude_unset=True),
            school_id,
        )

    def delete_event(self, event_id, school_id):
        """Delete calendar event."""
        return self._event_service.delete_calendar_event(event_id, school_id)

    def get_upcoming_events(self, school_id, limit=10):
        """Get upcoming events for a school."""
        from datetime import datetime
        now = datetime.utcnow()
        
        events = self.db.execute(
            select(CalendarEvent).where(
                CalendarEvent.school_id == school_id,
                CalendarEvent.start_time >= now
            ).order_by(CalendarEvent.start_time.asc()).limit(limit)
        ).scalars().all()
        
        return events

    def get_student_lesson_events(self, student_id, school_id, start_date=None, end_date=None):
        """Get lesson events for a specific student within date range."""
        from sqlalchemy import select
        from solmaior_backend.db.models.core import LessonStudent

        # Get lessons for this student
        query = select(Lesson).join(LessonStudent).where(
            Lesson.school_id == school_id,
            LessonStudent.student_id == student_id
        )

        # Filter by date range if provided
        if start_date:
            query = query.where(Lesson.date >= start_date.date())
        if end_date:
            query = query.where(Lesson.date <= end_date.date())

        query = query.order_by(Lesson.date, Lesson.start_time)

        lessons = self.db.execute(query).scalars().all()

        # Convert to calendar event format
        calendar_events = []

        for lesson in lessons:
            # Get course name safely
            course_name = lesson.course.name if lesson.course else 'Aula Particular'

            # Get teacher name safely
            teacher_name = lesson.teacher.name if lesson.teacher else 'Professor não informado'

            # Get room name safely
            room_name = lesson.room.name if lesson.room else 'Sala não definida'

            # Get student count
            student_count = len(lesson.students) if hasattr(lesson, 'students') else 0

            calendar_events.append({
                'id': f'lesson_{lesson.id}',
                'title': f'{course_name} - {teacher_name}',
                'start': f"{lesson.date}T{lesson.start_time}",
                'end': f"{lesson.date}T{lesson.end_time}",
                'backgroundColor': '#3B82F6' if lesson.status == 'scheduled' else '#10B981' if lesson.status == 'confirmed' else '#F59E0B',
                'extendedProps': {
                    'type': 'lesson',
                    'course': course_name,
                    'teacher': teacher_name,
                    'room': room_name,
                    'status': lesson.status,
                    'max_students': lesson.max_students,
                    'student_count': student_count,
                    'notes': lesson.notes
                }
            })

        return calendar_events
