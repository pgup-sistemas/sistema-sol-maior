"""Pydantic schemas for LessonReschedule model."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class LessonRescheduleBase(BaseModel):
    """Base schema for LessonReschedule."""
    
    original_lesson_id: UUID = Field(..., description="Original lesson ID")
    initiated_by: Literal["student", "teacher", "school"] = Field(
        ...,
        description="Who initiated the reschedule request"
    )
    justification: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Justification for reschedule"
    )
    new_date: Optional[date] = Field(None, description="Proposed new date")
    new_start_time: Optional[time] = Field(None, description="Proposed new start time")
    new_end_time: Optional[time] = Field(None, description="Proposed new end time")
    new_room_id: Optional[UUID] = Field(None, description="Proposed new room ID")


class LessonRescheduleCreate(LessonRescheduleBase):
    """Schema for creating a LessonReschedule."""
    
    ticket_id: Optional[UUID] = Field(
        None,
        description="Related communication ticket ID"
    )


class LessonRescheduleUpdate(BaseModel):
    """Schema for updating a LessonReschedule."""
    
    justification: Optional[str] = Field(None, min_length=10, max_length=2000)
    new_date: Optional[date] = None
    new_start_time: Optional[time] = None
    new_end_time: Optional[time] = None
    new_room_id: Optional[UUID] = None


class LessonRescheduleResponse(LessonRescheduleBase):
    """Schema for LessonReschedule response."""
    
    id: UUID
    school_id: UUID
    ticket_id: Optional[UUID] = None
    new_lesson_id: Optional[UUID] = None
    requested_by_id: UUID
    approval_status: Literal["pending", "approved", "declined"]
    approved_by_id: Optional[UUID] = None
    approved_at: Optional[datetime] = None
    reason_for_decline: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LessonRescheduleWithDetails(LessonRescheduleResponse):
    """Schema for LessonReschedule with details."""
    
    original_lesson_date: datetime
    original_lesson_teacher: str
    original_lesson_student: str
    requested_by_name: str
    approved_by_name: Optional[str] = None
    new_lesson_created: bool = False
    days_since_request: Optional[int] = None


class LessonRescheduleListResponse(BaseModel):
    """Schema for paginated LessonReschedule list."""
    
    items: list[LessonRescheduleResponse]
    total: int
    page: int
    per_page: int
    pages: int


class LessonRescheduleApproveRequest(BaseModel):
    """Schema for approving a reschedule request."""
    
    create_new_lesson: bool = Field(
        default=True,
        description="Automatically create the new lesson"
    )
    new_date: Optional[date] = Field(
        None,
        description="Override new date (if different from request)"
    )
    new_start_time: Optional[time] = Field(
        None,
        description="Override new start time"
    )
    new_end_time: Optional[time] = Field(
        None,
        description="Override new end time"
    )
    new_room_id: Optional[UUID] = Field(
        None,
        description="Override new room"
    )
    notes: Optional[str] = Field(None, max_length=500, description="Approval notes")


class LessonRescheduleDeclineRequest(BaseModel):
    """Schema for declining a reschedule request."""
    
    reason_for_decline: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Reason for declining"
    )
    offer_alternative: bool = Field(
        default=False,
        description="Offer alternative date/time"
    )
    alternative_dates: Optional[list[datetime]] = Field(
        None,
        max_length=5,
        description="Alternative date/time options"
    )


class LessonRescheduleApproveResponse(BaseModel):
    """Schema for reschedule approval response."""
    
    success: bool
    message: str
    new_lesson_id: Optional[UUID] = None
    original_lesson_cancelled: bool = False


class RescheduleStats(BaseModel):
    """Schema for reschedule statistics."""

    total_requests: int
    pending_count: int
    approved_count: int
    declined_count: int
    approval_rate: Optional[float] = None  # Percentage
    average_response_time_hours: Optional[float] = None
    by_initiator: dict[str, int] = Field(default_factory=dict)
    by_reason: dict[str, int] = Field(default_factory=dict)


class ConflictCheckRequest(BaseModel):
    """Schema for checking reschedule conflicts."""

    new_date: Optional[date] = Field(None, description="Proposed new date")
    new_start_time: Optional[time] = Field(None, description="Proposed new start time")
    new_end_time: Optional[time] = Field(None, description="Proposed new end time")
    new_room_id: Optional[UUID] = Field(None, description="Proposed new room ID")


class ConflictCheckResponse(BaseModel):
    """Schema for conflict check response."""

    has_conflicts: bool = Field(..., description="Whether there are any conflicts")
    teacher_conflict: bool = Field(default=False, description="Teacher availability conflict")
    room_conflict: bool = Field(default=False, description="Room availability conflict")
    buffer_conflict: bool = Field(default=False, description="Teacher buffer time conflict")
    capacity_conflict: bool = Field(default=False, description="Room capacity conflict")
    details: list[str] = Field(default_factory=list, description="Detailed conflict descriptions")


class AlternativeTimeSuggestion(BaseModel):
    """Schema for alternative time suggestion."""

    date: str = Field(..., description="Suggested date (ISO format)")
    start_time: str = Field(..., description="Suggested start time (ISO format)")
    end_time: str = Field(..., description="Suggested end time (ISO format)")
    day_of_week: str = Field(..., description="Day of the week")
    formatted_date: str = Field(..., description="Formatted date for display")


class AlternativeSuggestionsRequest(BaseModel):
    """Schema for requesting alternative time suggestions."""

    preferred_date: Optional[date] = Field(None, description="Preferred start date for suggestions")
    days_ahead: int = Field(default=7, ge=1, le=30, description="Days to look ahead")
    max_suggestions: int = Field(default=5, ge=1, le=20, description="Maximum number of suggestions")


class AlternativeSuggestionsResponse(BaseModel):
    """Schema for alternative suggestions response."""

    suggestions: list[AlternativeTimeSuggestion] = Field(default_factory=list, description="List of alternative time slots")
    total_found: int = Field(..., description="Total number of available slots found")
