"""Schedule module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator

from solmaior_backend.db.models.extended import EventStatus, EventType, RecurrenceType


class AvailabilityStatus(str, Enum):
    """Availability status."""
    AVAILABLE = "available"
    BUSY = "busy"
    UNAVAILABLE = "unavailable"
    PREFERRED = "preferred"


class BookingStatus(str, Enum):
    """Booking status."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


# Calendar Event Schemas
class CalendarEventBase(BaseModel):
    """Base calendar event schema aligned with extended CalendarEvent."""

    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    event_type: EventType
    status: EventStatus = EventStatus.SCHEDULED
    start_time: datetime
    end_time: datetime
    timezone: str = Field("America/Sao_Paulo", max_length=50)
    location: Optional[str] = Field(None, max_length=200)
    is_all_day: bool = False
    is_recurring: bool = False
    recurrence_type: RecurrenceType = RecurrenceType.NONE
    recurrence_pattern: Optional[str] = Field(None, max_length=500)
    recurrence_end_date: Optional[date] = None
    color_hex: str = Field("#3B82F6", min_length=4, max_length=7)
    max_participants: Optional[int] = Field(None, ge=1)
    current_participants: int = Field(0, ge=0)

    @validator("end_time")
    def validate_end_time(cls, v, values):
        start_time = values.get("start_time")
        if start_time and v <= start_time:
            raise ValueError("end_time must be after start_time")
        return v

    @validator("recurrence_type")
    def validate_recurrence_type(cls, v, values):
        is_recurring = values.get("is_recurring")
        if is_recurring and v == RecurrenceType.NONE:
            raise ValueError("recurrence_type must be provided when is_recurring is True")
        if not is_recurring and v != RecurrenceType.NONE:
            raise ValueError("recurrence_type must be 'none' when is_recurring is False")
        return v


class CalendarEventCreate(CalendarEventBase):
    """Schema for creating calendar events."""

    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None
    course_id: Optional[uuid.UUID] = None
    room_id: Optional[uuid.UUID] = None


class CalendarEventUpdate(BaseModel):
    """Schema for updating calendar events."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    event_type: Optional[EventType] = None
    status: Optional[EventStatus] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    timezone: Optional[str] = Field(None, max_length=50)
    location: Optional[str] = Field(None, max_length=200)
    is_all_day: Optional[bool] = None
    is_recurring: Optional[bool] = None
    recurrence_type: Optional[RecurrenceType] = None
    recurrence_pattern: Optional[str] = Field(None, max_length=500)
    recurrence_end_date: Optional[date] = None
    color_hex: Optional[str] = Field(None, min_length=4, max_length=7)
    max_participants: Optional[int] = Field(None, ge=1)
    current_participants: Optional[int] = Field(None, ge=0)
    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None
    course_id: Optional[uuid.UUID] = None
    room_id: Optional[uuid.UUID] = None

    @validator("end_time")
    def validate_update_end_time(cls, v, values):
        start_time = values.get("start_time")
        if start_time and v and v <= start_time:
            raise ValueError("end_time must be after start_time")
        return v


class CalendarEventResponse(CalendarEventBase):
    """Schema for calendar event response."""

    id: uuid.UUID
    school_id: uuid.UUID
    teacher_id: Optional[uuid.UUID]
    student_id: Optional[uuid.UUID]
    course_id: Optional[uuid.UUID]
    room_id: Optional[uuid.UUID]
    created_by_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Availability Schemas
class AvailabilityBase(BaseModel):
    """Base availability schema."""
    day_of_week: int = Field(..., ge=0, le=6)  # 0 = Monday, 6 = Sunday
    start_time: time
    end_time: time
    status: AvailabilityStatus
    max_bookings: int = Field(1, ge=1)
    break_duration: int = Field(0, ge=0)  # Break duration in minutes
    notes: Optional[str] = Field(None, max_length=500)

    @validator('end_time')
    def validate_end_time(cls, v, values):
        if 'start_time' in values and v <= values['start_time']:
            raise ValueError('end_time must be after start_time')
        return v


class AvailabilityCreate(AvailabilityBase):
    """Schema for creating availability."""
    teacher_id: uuid.UUID


class AvailabilityUpdate(BaseModel):
    """Schema for updating availability."""
    day_of_week: Optional[int] = Field(None, ge=0, le=6)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    status: Optional[AvailabilityStatus] = None
    max_bookings: Optional[int] = Field(None, ge=1)
    break_duration: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = Field(None, max_length=500)


class AvailabilityResponse(AvailabilityBase):
    """Schema for availability response."""
    id: uuid.UUID
    school_id: uuid.UUID
    teacher_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Booking/Reservation Schemas
class BookingBase(BaseModel):
    """Base booking schema."""
    title: str = Field(..., min_length=1, max_length=200)
    start_datetime: datetime
    end_datetime: datetime
    notes: Optional[str] = Field(None, max_length=1000)
    status: BookingStatus = BookingStatus.PENDING

    @validator('end_datetime')
    def validate_end_datetime(cls, v, values):
        if 'start_datetime' in values and v <= values['start_datetime']:
            raise ValueError('end_datetime must be after start_datetime')
        return v


class BookingCreate(BookingBase):
    """Schema for creating bookings."""
    teacher_id: uuid.UUID
    student_id: uuid.UUID
    room_id: Optional[uuid.UUID] = None
    lesson_id: Optional[uuid.UUID] = None


class BookingUpdate(BaseModel):
    """Schema for updating bookings."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=1000)
    status: Optional[BookingStatus] = None
    room_id: Optional[uuid.UUID] = None
    lesson_id: Optional[uuid.UUID] = None


class BookingResponse(BookingBase):
    """Schema for booking response."""
    id: uuid.UUID
    school_id: uuid.UUID
    teacher_id: uuid.UUID
    student_id: uuid.UUID
    room_id: Optional[uuid.UUID]
    lesson_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
    created_by: uuid.UUID
    confirmed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Search and Filter Schemas
class CalendarEventSearchRequest(BaseModel):
    """Schema for calendar event search aligned with extended model."""

    query: Optional[str] = Field(None, max_length=200)
    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None
    course_id: Optional[uuid.UUID] = None
    event_type: Optional[EventType] = None
    status: Optional[EventStatus] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    room_id: Optional[uuid.UUID] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class AvailabilitySearchRequest(BaseModel):
    """Schema for availability search."""
    teacher_id: Optional[uuid.UUID] = None
    day_of_week: Optional[int] = Field(None, ge=0, le=6)
    status: Optional[AvailabilityStatus] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class BookingSearchRequest(BaseModel):
    """Schema for booking search."""
    query: Optional[str] = Field(None, max_length=200)
    teacher_id: Optional[uuid.UUID] = None
    student_id: Optional[uuid.UUID] = None
    status: Optional[BookingStatus] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    room_id: Optional[uuid.UUID] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


# Time Slot Schemas
class TimeSlot(BaseModel):
    """Time slot representation."""
    start_time: time
    end_time: time
    available: bool = True
    status: Optional[AvailabilityStatus] = None


class DayAvailability(BaseModel):
    """Daily availability representation."""
    date: date
    time_slots: List[TimeSlot]


class AvailabilityCalendar(BaseModel):
    """Calendar availability for a date range."""
    teacher_id: uuid.UUID
    date_from: date
    date_to: date
    daily_availability: List[DayAvailability]


# Bulk Operations Schemas
class BulkAvailabilityCreate(BaseModel):
    """Schema for bulk availability creation."""
    teacher_id: uuid.UUID
    availabilities: List[AvailabilityCreate]


class BulkBookingCreate(BaseModel):
    """Schema for bulk booking creation."""
    bookings: List[BookingCreate]


# Statistics Schemas
class ScheduleStats(BaseModel):
    """Schedule statistics schema."""
    total_events: int
    total_bookings: int
    confirmed_bookings: int
    pending_bookings: int
    cancelled_bookings: int
    completed_bookings: int
    upcoming_events: int
    teacher_workload: Dict[str, int]  # teacher_id -> booking_count
    room_utilization: Dict[str, int]  # room_id -> booking_count


class TeacherWorkload(BaseModel):
    """Teacher workload statistics."""
    teacher_id: uuid.UUID
    teacher_name: str
    total_bookings: int
    confirmed_bookings: int
    completed_bookings: int
    upcoming_bookings: int
    hours_scheduled: Decimal
    utilization_rate: Decimal


class RoomUtilization(BaseModel):
    """Room utilization statistics."""
    room_id: uuid.UUID
    room_name: str
    total_bookings: int
    hours_booked: Decimal
    utilization_rate: Decimal


# Conflict Detection Schemas
class ConflictInfo(BaseModel):
    """Information about scheduling conflicts."""
    conflicting_event_id: uuid.UUID
    conflict_type: str
    conflict_description: str


class SchedulingConflict(BaseModel):
    """Scheduling conflict detection result."""
    has_conflicts: bool
    conflicts: List[ConflictInfo]
    suggested_alternatives: List[datetime]


# Recurrence Schemas
class RecurrencePattern(BaseModel):
    """Recurrence pattern for recurring events."""

    type: RecurrenceType
    interval: int = Field(1, ge=1)  # Every X days/weeks/months
    days_of_week: Optional[List[int]] = Field(None, ge=0, le=6)  # For weekly patterns
    day_of_month: Optional[int] = Field(None, ge=1, le=31)  # For monthly patterns
    end_date: Optional[date] = None
    max_occurrences: Optional[int] = Field(None, ge=1)


class RecurringEventCreate(BaseModel):
    """Schema for creating recurring events."""
    base_event: CalendarEventCreate
    recurrence_pattern: RecurrencePattern


class RecurringEventResponse(BaseModel):
    """Response for recurring event creation."""
    base_event: CalendarEventResponse
    generated_events: List[CalendarEventResponse]
    total_occurrences: int
