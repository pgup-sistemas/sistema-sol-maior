"""Schedule service classes following SolMaior SPEC."""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_, desc, asc, not_

from solmaior_backend.extensions import db
from solmaior_backend.db.models.extended import CalendarEvent as ExtendedCalendarEvent
from solmaior_backend.api.schemas.schedule import (
    CalendarEventCreate,
    CalendarEventUpdate,
    AvailabilityCreate,
    AvailabilityUpdate,
    BookingCreate,
    BookingUpdate,
    CalendarEventSearchRequest,
    AvailabilitySearchRequest,
    BookingSearchRequest,
    BulkAvailabilityCreate,
    BulkBookingCreate,
    AvailabilityCalendar,
    TimeSlot,
    DayAvailability,
    ScheduleStats,
    TeacherWorkload,
    RoomUtilization,
    SchedulingConflict,
    ConflictInfo,
    RecurringEventCreate,
    RecurringEventResponse,
    RecurrencePattern,
    EventType,
    EventStatus,
    AvailabilityStatus,
    BookingStatus,
    RecurrenceType,
)


class CalendarEventService:
    """Service for calendar event management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_event(
        self,
        event_data: CalendarEventCreate,
        school_id: uuid.UUID,
        created_by: uuid.UUID,
    ) -> ExtendedCalendarEvent:
        """Create a new calendar event using the extended model."""
        from solmaior_backend.db.models.core import Teacher, Student, Room, Course

        # Validate teacher exists (optional field, only check if provided)
        if event_data.teacher_id:
            teacher = self.db.execute(
                select(Teacher.id).where(
                    and_(Teacher.id == event_data.teacher_id, Teacher.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not teacher:
                raise ValueError("Teacher not found")

        # Validate student exists (optional field)
        if event_data.student_id:
            student = self.db.execute(
                select(Student.id).where(
                    and_(Student.id == event_data.student_id, Student.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not student:
                raise ValueError("Student not found")

        # Validate room exists when provided
        if event_data.room_id:
            room = self.db.execute(
                select(Room.id).where(
                    and_(Room.id == event_data.room_id, Room.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not room:
                raise ValueError("Room not found")

        # Validate course exists when provided
        if event_data.course_id:
            course = self.db.execute(
                select(Course.id).where(
                    and_(Course.id == event_data.course_id, Course.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not course:
                raise ValueError("Course not found")

        # Create extended event
        event = ExtendedCalendarEvent(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by_id=created_by,
            title=event_data.title,
            description=event_data.description,
            event_type=event_data.event_type,
            status=event_data.status,
            start_time=event_data.start_time,
            end_time=event_data.end_time,
            timezone=event_data.timezone,
            location=event_data.location,
            is_all_day=event_data.is_all_day,
            is_recurring=event_data.is_recurring,
            recurrence_type=event_data.recurrence_type,
            recurrence_pattern=event_data.recurrence_pattern,
            recurrence_end_date=event_data.recurrence_end_date,
            color_hex=event_data.color_hex,
            max_participants=event_data.max_participants,
            current_participants=event_data.current_participants,
            teacher_id=event_data.teacher_id,
            student_id=event_data.student_id,
            course_id=event_data.course_id,
            room_id=event_data.room_id,
        )

        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)

        return event

    def update_event(
        self,
        event_id: uuid.UUID,
        update_data: dict,
        school_id: Optional[uuid.UUID] = None,
    ) -> Optional[ExtendedCalendarEvent]:
        """Update calendar event information."""

        query = select(ExtendedCalendarEvent).where(ExtendedCalendarEvent.id == event_id)
        if school_id:
            query = query.where(ExtendedCalendarEvent.school_id == school_id)

        event = self.db.execute(query).scalar_one_or_none()

        if not event:
            return None

        # Validate relations if updating foreign keys
        if update_data.get("teacher_id") and school_id:
            teacher = self.db.execute(
                select(Teacher.id).where(
                    and_(Teacher.id == update_data["teacher_id"], Teacher.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not teacher:
                raise ValueError("Teacher not found")

        if update_data.get("student_id") and school_id:
            student = self.db.execute(
                select(Student.id).where(
                    and_(Student.id == update_data["student_id"], Student.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not student:
                raise ValueError("Student not found")

        if update_data.get("room_id") and school_id:
            room = self.db.execute(
                select(Room.id).where(
                    and_(Room.id == update_data["room_id"], Room.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not room:
                raise ValueError("Room not found")

        if update_data.get("course_id") and school_id:
            course = self.db.execute(
                select(Course.id).where(
                    and_(Course.id == update_data["course_id"], Course.school_id == school_id)
                )
            ).scalar_one_or_none()
            if not course:
                raise ValueError("Course not found")

        for field, value in update_data.items():
            if hasattr(event, field) and value is not None:
                setattr(event, field, value)

        self.db.commit()
        self.db.refresh(event)

        return event

    def get_event_by_id(
        self, event_id: uuid.UUID, school_id: uuid.UUID
    ) -> Optional[ExtendedCalendarEvent]:
        """Get calendar event by ID with tenant validation."""

        event = self.db.execute(
            select(ExtendedCalendarEvent).where(
                and_(ExtendedCalendarEvent.id == event_id, ExtendedCalendarEvent.school_id == school_id)
            )
        ).scalar_one_or_none()

        return event

    def get_events_list(
        self,
        school_id: uuid.UUID,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[dict] = None,
    ) -> Tuple[List[ExtendedCalendarEvent], int]:
        """Get paginated list of calendar events."""

        query = select(ExtendedCalendarEvent).where(ExtendedCalendarEvent.school_id == school_id)

        if filters:
            if filters.get("teacher_id"):
                query = query.where(ExtendedCalendarEvent.teacher_id == filters["teacher_id"])
            if filters.get("student_id"):
                query = query.where(ExtendedCalendarEvent.student_id == filters["student_id"])
            if filters.get("event_type"):
                query = query.where(ExtendedCalendarEvent.event_type == filters["event_type"])
            if filters.get("status"):
                query = query.where(ExtendedCalendarEvent.status == filters["status"])
            if filters.get("date_from"):
                query = query.where(ExtendedCalendarEvent.start_time >= filters["date_from"])
            if filters.get("date_to"):
                query = query.where(ExtendedCalendarEvent.start_time <= filters["date_to"])
            if filters.get("room_id"):
                query = query.where(ExtendedCalendarEvent.room_id == filters["room_id"])
            if filters.get("course_id"):
                query = query.where(ExtendedCalendarEvent.course_id == filters["course_id"])

        total = self.db.execute(select(func.count()).select_from(query.subquery())).scalar()

        events = (
            self.db.execute(
                query.order_by(ExtendedCalendarEvent.start_time)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )

        return events, total

    def search_events(
        self,
        search_request: CalendarEventSearchRequest,
        school_id: uuid.UUID,
    ) -> Tuple[List[ExtendedCalendarEvent], int]:
        """Search calendar events with advanced filters."""

        query = select(ExtendedCalendarEvent).where(ExtendedCalendarEvent.school_id == school_id)

        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    ExtendedCalendarEvent.title.ilike(search_term),
                    ExtendedCalendarEvent.description.ilike(search_term),
                    ExtendedCalendarEvent.location.ilike(search_term),
                )
            )

        if search_request.teacher_id:
            query = query.where(ExtendedCalendarEvent.teacher_id == search_request.teacher_id)
        if search_request.student_id:
            query = query.where(ExtendedCalendarEvent.student_id == search_request.student_id)
        if search_request.event_type:
            query = query.where(ExtendedCalendarEvent.event_type == search_request.event_type)
        if search_request.status:
            query = query.where(ExtendedCalendarEvent.status == search_request.status)
        if search_request.date_from:
            query = query.where(ExtendedCalendarEvent.start_time >= search_request.date_from)
        if search_request.date_to:
            query = query.where(ExtendedCalendarEvent.start_time <= search_request.date_to)
        if search_request.room_id:
            query = query.where(ExtendedCalendarEvent.room_id == search_request.room_id)

        total = self.db.execute(select(func.count()).select_from(query.subquery())).scalar()

        events = (
            self.db.execute(
                query.order_by(ExtendedCalendarEvent.start_time)
                .offset((search_request.page - 1) * search_request.page_size)
                .limit(search_request.page_size)
            )
            .scalars()
            .all()
        )

        return events, total

    def get_events_by_date_range(
        self,
        school_id: uuid.UUID,
        start_date: date,
        end_date: date,
        filters: Optional[dict] = None,
    ) -> List[ExtendedCalendarEvent]:
        """Get events within a date range."""

        start_datetime = datetime.combine(start_date, time.min)
        end_datetime = datetime.combine(end_date, time.max)

        query = select(ExtendedCalendarEvent).where(
            and_(
                ExtendedCalendarEvent.school_id == school_id,
                ExtendedCalendarEvent.start_time >= start_datetime,
                ExtendedCalendarEvent.start_time <= end_datetime,
            )
        )

        if filters:
            if filters.get("teacher_id"):
                query = query.where(ExtendedCalendarEvent.teacher_id == filters["teacher_id"])
            if filters.get("student_id"):
                query = query.where(ExtendedCalendarEvent.student_id == filters["student_id"])
            if filters.get("event_type"):
                query = query.where(ExtendedCalendarEvent.event_type == filters["event_type"])
            if filters.get("status"):
                query = query.where(ExtendedCalendarEvent.status == filters["status"])
            if filters.get("room_id"):
                query = query.where(ExtendedCalendarEvent.room_id == filters["room_id"])
            if filters.get("course_id"):
                query = query.where(ExtendedCalendarEvent.course_id == filters["course_id"])

        events = (
            self.db.execute(query.order_by(ExtendedCalendarEvent.start_time)).scalars().all()
        )

        return events

    def delete_event(self, event_id: uuid.UUID, school_id: Optional[uuid.UUID] = None) -> bool:
        """Delete a calendar event."""

        query = select(ExtendedCalendarEvent).where(ExtendedCalendarEvent.id == event_id)
        if school_id:
            query = query.where(ExtendedCalendarEvent.school_id == school_id)

        event = self.db.execute(query).scalar_one_or_none()

        if not event:
            return False

        self.db.delete(event)
        self.db.commit()

        return True

    def create_recurring_event(self, recurring_data: RecurringEventCreate,
                              school_id: uuid.UUID, created_by: uuid.UUID) -> RecurringEventResponse:
        """Create a recurring calendar event."""
        base_event = self.create_event(recurring_data.base_event, school_id, created_by)
        
        generated_events = []
        pattern = recurring_data.recurrence_pattern
        
        # Generate recurring events based on pattern
        current_start = recurring_data.base_event.start_time
        current_end = recurring_data.base_event.end_time
        occurrence_count = 0
        
        while occurrence_count < (pattern.max_occurrences or 100):
            # Check if we've reached the end date
            if pattern.end_date and current_start.date() > pattern.end_date:
                break
            
            # Create event data for this occurrence
            recurrence_pattern = (
                json.dumps(recurring_data.recurrence_pattern.dict())
                if hasattr(recurring_data.recurrence_pattern, "dict")
                else recurring_data.recurrence_pattern
            )

            event_data = CalendarEventCreate(
                title=recurring_data.base_event.title,
                description=recurring_data.base_event.description,
                event_type=recurring_data.base_event.event_type,
                status=recurring_data.base_event.status,
                start_time=current_start,
                end_time=current_end,
                timezone=recurring_data.base_event.timezone,
                location=recurring_data.base_event.location,
                is_all_day=recurring_data.base_event.is_all_day,
                is_recurring=True,
                recurrence_type=pattern.type,
                recurrence_pattern=recurrence_pattern,
                recurrence_end_date=recurring_data.recurrence_pattern.end_date,
                color_hex=recurring_data.base_event.color_hex,
                max_participants=recurring_data.base_event.max_participants,
                current_participants=recurring_data.base_event.current_participants,
                teacher_id=recurring_data.base_event.teacher_id,
                student_id=recurring_data.base_event.student_id,
                course_id=recurring_data.base_event.course_id,
                room_id=recurring_data.base_event.room_id,
            )
            
            # Skip the first occurrence as it's already created
            if occurrence_count > 0:
                event = self.create_event(event_data, school_id, created_by)
                generated_events.append(event)
            
            # Calculate next occurrence
            if pattern.type == RecurrenceType.DAILY:
                current_start += timedelta(days=pattern.interval)
                current_end += timedelta(days=pattern.interval)
            elif pattern.type == RecurrenceType.WEEKLY:
                current_start += timedelta(weeks=pattern.interval)
                current_end += timedelta(weeks=pattern.interval)
            elif pattern.type == RecurrenceType.MONTHLY:
                current_start = self._add_months(current_start, pattern.interval)
                current_end = self._add_months(current_end, pattern.interval)
            elif pattern.type == RecurrenceType.YEARLY:
                current_start = self._add_years(current_start, pattern.interval)
                current_end = self._add_years(current_end, pattern.interval)
            
            occurrence_count += 1
        
        return RecurringEventResponse(
            base_event=base_event,
            generated_events=generated_events,
            total_occurrences=len(generated_events) + 1
        )

    def _add_months(self, dt: datetime, months: int) -> datetime:
        """Add months to a datetime."""
        year = dt.year + (dt.month - 1 + months) // 12
        month = (dt.month - 1 + months) % 12 + 1
        day = min(dt.day, 31 if month in [1, 3, 5, 7, 8, 10, 12] else 30 if month != 2 else 28)
        return dt.replace(year=year, month=month, day=day)

    def _add_years(self, dt: datetime, years: int) -> datetime:
        """Add years to a datetime."""
        try:
            return dt.replace(year=dt.year + years)
        except ValueError:
            # Handle February 29th on non-leap years
            return dt.replace(year=dt.year + years, month=3, day=1)

    def check_conflicts(self, event_data: CalendarEventCreate, school_id: uuid.UUID,
                       exclude_event_id: Optional[uuid.UUID] = None) -> SchedulingConflict:
        """Check for scheduling conflicts."""
        # Build conflict query
        query = select(ExtendedCalendarEvent).where(
            and_(
                ExtendedCalendarEvent.school_id == school_id,
                or_(
                    and_(
                        ExtendedCalendarEvent.start_time <= event_data.start_time,
                        ExtendedCalendarEvent.end_time > event_data.start_time,
                    ),
                    and_(
                        ExtendedCalendarEvent.start_time < event_data.end_time,
                        ExtendedCalendarEvent.end_time >= event_data.end_time,
                    ),
                    and_(
                        ExtendedCalendarEvent.start_time >= event_data.start_time,
                        ExtendedCalendarEvent.end_time <= event_data.end_time,
                    ),
                ),
            )
        )

        # Exclude specific event if updating
        if exclude_event_id:
            query = query.where(ExtendedCalendarEvent.id != exclude_event_id)

        # Ignore cancelled/completed events when checking for conflicts
        query = query.where(ExtendedCalendarEvent.status.in_(["scheduled", "in_progress", "rescheduled"]))

        # Filter by teacher
        if event_data.teacher_id:
            query = query.where(ExtendedCalendarEvent.teacher_id == event_data.teacher_id)

        # Filter by room if specified
        if event_data.room_id:
            query = query.where(ExtendedCalendarEvent.room_id == event_data.room_id)

        conflicts = self.db.execute(query).scalars().all()

        if not conflicts:
            return SchedulingConflict(has_conflicts=False, conflicts=[], suggested_alternatives=[])

        # Build conflict info
        conflict_list = []
        for conflict in conflicts:
            conflict_type = []
            if conflict.teacher_id == event_data.teacher_id:
                conflict_type.append("teacher")
            if conflict.room_id == event_data.room_id:
                conflict_type.append("room")

            conflict_list.append(
                ConflictInfo(
                    conflicting_event_id=conflict.id,
                    conflict_type=", ".join(conflict_type) if conflict_type else "time",
                    conflict_description=f"Conflict with '{conflict.title}' on {conflict.start_time}"
                )
            )

        # Suggest alternative times (simple implementation)
        alternatives = self._suggest_alternative_times(event_data, school_id)

        return SchedulingConflict(
            has_conflicts=True,
            conflicts=conflict_list,
            suggested_alternatives=alternatives
        )

    def _suggest_alternative_times(self, event_data: CalendarEventCreate, school_id: uuid.UUID) -> List[datetime]:
        """Suggest alternative times for an event."""
        duration = event_data.end_time - event_data.start_time
        alternatives: List[datetime] = []

        # Try next available slots for the next 7 days
        for day_offset in range(1, 8):
            candidate_start = event_data.start_time + timedelta(days=day_offset)
            candidate_end = candidate_start + duration

            test_event = CalendarEventCreate(
                title="conflict-check",
                event_type=event_data.event_type,
                status=event_data.status,
                start_time=candidate_start,
                end_time=candidate_end,
                timezone=event_data.timezone,
                location=event_data.location,
                is_all_day=event_data.is_all_day,
                is_recurring=False,
                recurrence_type=RecurrenceType.NONE,
                recurrence_pattern=None,
                color_hex=event_data.color_hex,
                max_participants=event_data.max_participants,
                current_participants=event_data.current_participants,
                teacher_id=event_data.teacher_id,
                student_id=event_data.student_id,
                course_id=event_data.course_id,
                room_id=event_data.room_id,
            )

            conflict_check = self.check_conflicts(test_event, school_id)
            if not conflict_check.has_conflicts:
                alternatives.append(candidate_start)
                if len(alternatives) >= 3:
                    break

        return alternatives


class AvailabilityService:
    """Service for availability management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_availability(self, availability_data: AvailabilityCreate, school_id: uuid.UUID) -> dict:
        """Create a new availability."""
        from solmaior_backend.db.models.core import Availability, Teacher

        # Validate teacher exists
        teacher = self.db.execute(
            select(Teacher).where(
                and_(Teacher.id == availability_data.teacher_id, Teacher.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not teacher:
            raise ValueError("Teacher not found")

        # Check for overlapping availability
        existing = self.db.execute(
            select(Availability).where(
                and_(
                    Availability.school_id == school_id,
                    Availability.teacher_id == availability_data.teacher_id,
                    Availability.day_of_week == availability_data.day_of_week,
                    or_(
                        and_(
                            Availability.start_time <= availability_data.start_time,
                            Availability.end_time > availability_data.start_time
                        ),
                        and_(
                            Availability.start_time < availability_data.end_time,
                            Availability.end_time >= availability_data.end_time
                        ),
                        and_(
                            Availability.start_time >= availability_data.start_time,
                            Availability.end_time <= availability_data.end_time
                        )
                    )
                )
            )
        ).first()

        if existing:
            raise ValueError("Availability overlaps with existing availability")

        # Create availability
        availability = Availability(
            id=uuid.uuid4(),
            school_id=school_id,
            **availability_data.dict()
        )

        self.db.add(availability)
        self.db.commit()
        self.db.refresh(availability)

        return availability

    def update_availability(self, availability_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update availability information."""
        from solmaior_backend.db.models.core import Availability

        availability = self.db.execute(
            select(Availability).where(Availability.id == availability_id)
        ).scalar_one_or_none()

        if not availability:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(availability, field):
                setattr(availability, field, value)

        self.db.commit()
        self.db.refresh(availability)

        return availability

    def get_availability_by_id(self, availability_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get availability by ID with tenant validation."""
        from solmaior_backend.db.models.core import Availability

        availability = self.db.execute(
            select(Availability).where(
                and_(Availability.id == availability_id, Availability.school_id == school_id)
            )
        ).scalar_one_or_none()

        return availability

    def get_teacher_availability(self, teacher_id: uuid.UUID, school_id: uuid.UUID) -> List[dict]:
        """Get all availability for a teacher."""
        from solmaior_backend.db.models.core import Availability

        availabilities = self.db.execute(
            select(Availability).where(
                and_(Availability.teacher_id == teacher_id, Availability.school_id == school_id)
            ).order_by(Availability.day_of_week, Availability.start_time)
        ).scalars().all()

        return availabilities

    def get_availability_calendar(self, teacher_id: uuid.UUID, school_id: uuid.UUID,
                                 date_from: date, date_to: date) -> AvailabilityCalendar:
        """Get availability calendar for a date range."""
        # Get teacher's availability patterns
        availabilities = self.get_teacher_availability(teacher_id, school_id)
        
        # Generate daily availability
        daily_availability = []
        current_date = date_from
        
        while current_date <= date_to:
            day_of_week = current_date.weekday()
            
            # Find availability for this day of week
            day_availabilities = [a for a in availabilities if a.day_of_week == day_of_week]
            
            # Generate time slots
            time_slots = []
            for avail in day_availabilities:
                # Convert availability to time slots (e.g., 30-minute slots)
                slots = self._generate_time_slots(avail.start_time, avail.end_time, avail.status)
                time_slots.extend(slots)
            
            daily_availability.append(DayAvailability(
                date=current_date,
                time_slots=time_slots
            ))
            
            current_date += timedelta(days=1)
        
        return AvailabilityCalendar(
            teacher_id=teacher_id,
            date_from=date_from,
            date_to=date_to,
            daily_availability=daily_availability
        )

    def _generate_time_slots(self, start_time: time, end_time: time, status: AvailabilityStatus,
                            slot_duration: int = 30) -> List[TimeSlot]:
        """Generate time slots for a time range."""
        slots = []
        current_time = start_time
        
        while current_time < end_time:
            slot_end = (datetime.combine(date.today(), current_time) + timedelta(minutes=slot_duration)).time()
            
            if slot_end > end_time:
                slot_end = end_time
            
            slots.append(TimeSlot(
                start_time=current_time,
                end_time=slot_end,
                available=status == AvailabilityStatus.AVAILABLE or status == AvailabilityStatus.PREFERRED,
                status=status
            ))
            
            current_time = slot_end
        
        return slots

    def delete_availability(self, availability_id: uuid.UUID) -> bool:
        """Delete an availability."""
        from solmaior_backend.db.models.core import Availability

        availability = self.db.execute(
            select(Availability).where(Availability.id == availability_id)
        ).scalar_one_or_none()

        if not availability:
            return False

        self.db.delete(availability)
        self.db.commit()

        return True

    def bulk_create_availability(self, bulk_data: BulkAvailabilityCreate, school_id: uuid.UUID) -> List[dict]:
        """Create multiple availabilities."""
        created_availabilities = []
        
        for availability_data in bulk_data.availabilities:
            try:
                availability = self.create_availability(availability_data, school_id)
                created_availabilities.append(availability)
            except ValueError as e:
                # Skip conflicting availabilities but continue with others
                continue
        
        return created_availabilities


class BookingService:
    """Service for booking/reservation operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_booking(self, booking_data: BookingCreate, school_id: uuid.UUID, created_by: uuid.UUID) -> dict:
        """Create a new booking."""
        from solmaior_backend.db.models.core import Booking, Teacher, Student, Room

        # Validate teacher exists
        teacher = self.db.execute(
            select(Teacher).where(
                and_(Teacher.id == booking_data.teacher_id, Teacher.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not teacher:
            raise ValueError("Teacher not found")

        # Validate student exists
        student = self.db.execute(
            select(Student).where(
                and_(Student.id == booking_data.student_id, Student.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not student:
            raise ValueError("Student not found")

        # Validate room exists
        if booking_data.room_id:
            room = self.db.execute(
                select(Room).where(
                    and_(Room.id == booking_data.room_id, Room.school_id == school_id)
                )
            ).scalar_one_or_none()
            
            if not room:
                raise ValueError("Room not found")

        # Check availability conflicts
        if not self._check_booking_availability(booking_data, school_id):
            raise ValueError("Time slot is not available")

        # Create booking
        booking = Booking(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            **booking_data.dict()
        )

        self.db.add(booking)
        self.db.commit()
        self.db.refresh(booking)

        return booking

    def update_booking(self, booking_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update booking information."""
        from solmaior_backend.db.models.core import Booking

        booking = self.db.execute(
            select(Booking).where(Booking.id == booking_id)
        ).scalar_one_or_none()

        if not booking:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(booking, field):
                setattr(booking, field, value)

        self.db.commit()
        self.db.refresh(booking)

        return booking

    def get_booking_by_id(self, booking_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get booking by ID with tenant validation."""
        from solmaior_backend.db.models.core import Booking

        booking = self.db.execute(
            select(Booking).where(
                and_(Booking.id == booking_id, Booking.school_id == school_id)
            )
        ).scalar_one_or_none()

        return booking

    def get_bookings_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                         filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of bookings."""
        from solmaior_backend.db.models.core import Booking

        query = select(Booking).where(Booking.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('teacher_id'):
                query = query.where(Booking.teacher_id == filters['teacher_id'])
            if filters.get('student_id'):
                query = query.where(Booking.student_id == filters['student_id'])
            if filters.get('status'):
                query = query.where(Booking.status == filters['status'])
            if filters.get('date_from'):
                query = query.where(Booking.start_datetime >= filters['date_from'])
            if filters.get('date_to'):
                query = query.where(Booking.start_datetime <= filters['date_to'])
            if filters.get('room_id'):
                query = query.where(Booking.room_id == filters['room_id'])

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(Booking.start_datetime)
        query = query.offset((page - 1) * page_size).limit(page_size)

        bookings = self.db.execute(query).scalars().all()

        return bookings, total

    def search_bookings(self, search_request: BookingSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search bookings with advanced filters."""
        from solmaior_backend.db.models.core import Booking, Teacher, Student, User

        query = select(Booking).where(Booking.school_id == school_id)

        # Text search across related fields
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.join(Teacher).join(User, Teacher.user_id == User.id)
            query = query.join(Student).join(User, Student.user_id == User.id)
            query = query.where(
                or_(
                    Booking.title.ilike(search_term),
                    Booking.notes.ilike(search_term),
                    User.name.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.teacher_id:
            query = query.where(Booking.teacher_id == search_request.teacher_id)
        if search_request.student_id:
            query = query.where(Booking.student_id == search_request.student_id)
        if search_request.status:
            query = query.where(Booking.status == search_request.status)
        if search_request.date_from:
            query = query.where(Booking.start_datetime >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Booking.start_datetime <= search_request.date_to)
        if search_request.room_id:
            query = query.where(Booking.room_id == search_request.room_id)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(Booking.start_datetime)
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        bookings = self.db.execute(query).scalars().all()

        return bookings, total

    def confirm_booking(self, booking_id: uuid.UUID) -> Optional[dict]:
        """Confirm a booking."""
        booking = self.update_booking(booking_id, {
            'status': BookingStatus.CONFIRMED,
            'confirmed_at': datetime.utcnow()
        })

        return booking

    def cancel_booking(self, booking_id: uuid.UUID) -> Optional[dict]:
        """Cancel a booking."""
        booking = self.update_booking(booking_id, {
            'status': BookingStatus.CANCELLED,
            'cancelled_at': datetime.utcnow()
        })

        return booking

    def complete_booking(self, booking_id: uuid.UUID) -> Optional[dict]:
        """Mark a booking as completed."""
        booking = self.update_booking(booking_id, {
            'status': BookingStatus.COMPLETED
        })

        return booking

    def _check_booking_availability(self, booking_data: BookingCreate, school_id: uuid.UUID) -> bool:
        """Check if a time slot is available for booking."""
        from solmaior_backend.db.models.core import Booking

        # Check for conflicting bookings
        conflicting = self.db.execute(
            select(Booking).where(
                and_(
                    Booking.school_id == school_id,
                    Booking.teacher_id == booking_data.teacher_id,
                    Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]),
                    or_(
                        and_(
                            Booking.start_datetime <= booking_data.start_datetime,
                            Booking.end_datetime > booking_data.start_datetime
                        ),
                        and_(
                            Booking.start_datetime < booking_data.end_datetime,
                            Booking.end_datetime >= booking_data.end_datetime
                        )
                    )
                )
            )
        ).first()

        return conflicting is None

    def bulk_create_bookings(self, bulk_data: BulkBookingCreate, school_id: uuid.UUID, created_by: uuid.UUID) -> List[dict]:
        """Create multiple bookings."""
        created_bookings = []
        
        for booking_data in bulk_data.bookings:
            try:
                booking = self.create_booking(booking_data, school_id, created_by)
                created_bookings.append(booking)
            except ValueError as e:
                # Skip conflicting bookings but continue with others
                continue
        
        return created_bookings


class ScheduleCombinedService:
    """Combined schedule service for statistics and analytics."""

    def __init__(self, db: Session):
        self.db = db

    def get_schedule_stats(self, school_id: uuid.UUID) -> ScheduleStats:
        """Get comprehensive schedule statistics."""
        from solmaior_backend.db.models.core import CalendarEvent, Booking

        # Event statistics
        total_events = self.db.execute(
            select(func.count(CalendarEvent.id)).where(CalendarEvent.school_id == school_id)
        ).scalar()

        # Booking statistics
        total_bookings = self.db.execute(
            select(func.count(Booking.id)).where(Booking.school_id == school_id)
        ).scalar()

        confirmed_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(Booking.school_id == school_id, Booking.status == BookingStatus.CONFIRMED)
            )
        ).scalar()

        pending_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(Booking.school_id == school_id, Booking.status == BookingStatus.PENDING)
            )
        ).scalar()

        cancelled_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(Booking.school_id == school_id, Booking.status == BookingStatus.CANCELLED)
            )
        ).scalar()

        completed_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(Booking.school_id == school_id, Booking.status == BookingStatus.COMPLETED)
            )
        ).scalar()

        # Upcoming events (next 30 days)
        upcoming_events = self.db.execute(
            select(func.count(CalendarEvent.id)).where(
                and_(
                    CalendarEvent.school_id == school_id,
                    CalendarEvent.start_datetime >= datetime.utcnow(),
                    CalendarEvent.start_datetime <= datetime.utcnow() + timedelta(days=30)
                )
            )
        ).scalar()

        # Teacher workload
        teacher_workload = dict(self.db.execute(
            select(Booking.teacher_id, func.count(Booking.id))
            .where(and_(Booking.school_id == school_id, Booking.status == BookingStatus.CONFIRMED))
            .group_by(Booking.teacher_id)
        ).all())

        # Room utilization
        room_utilization = dict(self.db.execute(
            select(Booking.room_id, func.count(Booking.id))
            .where(and_(Booking.school_id == school_id, Booking.room_id.isnot(None)))
            .group_by(Booking.room_id)
        ).all())

        return ScheduleStats(
            total_events=total_events,
            total_bookings=total_bookings,
            confirmed_bookings=confirmed_bookings,
            pending_bookings=pending_bookings,
            cancelled_bookings=cancelled_bookings,
            completed_bookings=completed_bookings,
            upcoming_events=upcoming_events,
            teacher_workload=teacher_workload,
            room_utilization=room_utilization
        )

    def get_teacher_workload(self, teacher_id: uuid.UUID, school_id: uuid.UUID) -> TeacherWorkload:
        """Get detailed workload statistics for a teacher."""
        from solmaior_backend.db.models.core import Booking, Teacher, User

        # Validate teacher exists
        teacher = self.db.execute(
            select(Teacher, User).join(User).where(
                and_(Teacher.id == teacher_id, Teacher.school_id == school_id)
            )
        ).first()

        if not teacher:
            raise ValueError("Teacher not found")

        # Calculate statistics
        total_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(Booking.teacher_id == teacher_id, Booking.school_id == school_id)
            )
        ).scalar()

        confirmed_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(
                    Booking.teacher_id == teacher_id,
                    Booking.school_id == school_id,
                    Booking.status == BookingStatus.CONFIRMED
                )
            )
        ).scalar()

        completed_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(
                    Booking.teacher_id == teacher_id,
                    Booking.school_id == school_id,
                    Booking.status == BookingStatus.COMPLETED
                )
            )
        ).scalar()

        upcoming_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(
                    Booking.teacher_id == teacher_id,
                    Booking.school_id == school_id,
                    Booking.status == BookingStatus.CONFIRMED,
                    Booking.start_datetime >= datetime.utcnow()
                )
            )
        ).scalar()

        # Calculate hours scheduled
        bookings_with_duration = self.db.execute(
            select(
                func.sum(func.extract('epoch', Booking.end_datetime - Booking.start_datetime)) / 3600
            ).where(
                and_(
                    Booking.teacher_id == teacher_id,
                    Booking.school_id == school_id,
                    Booking.status == BookingStatus.COMPLETED
                )
            )
        ).scalar() or Decimal('0')

        # Calculate utilization rate (simplified - based on weekly hours)
        weekly_capacity = Decimal('40')  # 40 hours per week
        utilization_rate = (hours_scheduled / weekly_capacity * Decimal('100')) if weekly_capacity > 0 else Decimal('0')

        return TeacherWorkload(
            teacher_id=teacher_id,
            teacher_name=teacher[1].name,
            total_bookings=total_bookings,
            confirmed_bookings=confirmed_bookings,
            completed_bookings=completed_bookings,
            upcoming_bookings=upcoming_bookings,
            hours_scheduled=Decimal(str(hours_scheduled)),
            utilization_rate=utilization_rate
        )

    def get_room_utilization(self, room_id: uuid.UUID, school_id: uuid.UUID) -> RoomUtilization:
        """Get detailed utilization statistics for a room."""
        from solmaior_backend.db.models.core import Room, Booking

        # Validate room exists
        room = self.db.execute(
            select(Room).where(and_(Room.id == room_id, Room.school_id == school_id))
        ).scalar_one_or_none()

        if not room:
            raise ValueError("Room not found")

        # Calculate statistics
        total_bookings = self.db.execute(
            select(func.count(Booking.id)).where(
                and_(Booking.room_id == room_id, Booking.school_id == school_id)
            )
        ).scalar()

        # Calculate hours booked
        hours_booked = self.db.execute(
            select(
                func.sum(func.extract('epoch', Booking.end_datetime - Booking.start_datetime)) / 3600
            ).where(
                and_(
                    Booking.room_id == room_id,
                    Booking.school_id == school_id,
                    Booking.status.in_([BookingStatus.CONFIRMED, BookingStatus.COMPLETED])
                )
            )
        ).scalar() or Decimal('0')

        # Calculate utilization rate (simplified - based on daily hours)
        daily_capacity = Decimal('8')  # 8 hours per day
        utilization_rate = (hours_booked / daily_capacity * Decimal('100')) if daily_capacity > 0 else Decimal('0')

        return RoomUtilization(
            room_id=room_id,
            room_name=room.name,
            total_bookings=total_bookings,
            hours_booked=Decimal(str(hours_booked)),
            utilization_rate=utilization_rate
        )
