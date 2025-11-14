"""Pydantic schemas for WaitlistEntry model."""

from __future__ import annotations

from datetime import datetime, time
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, field_validator


class WaitlistEntryBase(BaseModel):
    """Base schema for WaitlistEntry."""
    
    student_id: UUID = Field(..., description="Student ID")
    course_id: UUID = Field(..., description="Course ID")
    preferred_teacher_id: Optional[UUID] = Field(None, description="Preferred teacher ID")
    preferred_day: Optional[int] = Field(
        None,
        ge=0,
        le=6,
        description="Preferred day of week (0=Monday, 6=Sunday)"
    )
    preferred_time: Optional[time] = Field(None, description="Preferred time")
    preferred_duration: Optional[Literal[30, 45, 60]] = Field(
        None,
        description="Preferred lesson duration in minutes"
    )
    priority: int = Field(default=0, description="Priority level (higher = more priority)")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")


class WaitlistEntryCreate(WaitlistEntryBase):
    """Schema for creating a WaitlistEntry."""
    pass


class WaitlistEntryUpdate(BaseModel):
    """Schema for updating a WaitlistEntry."""
    
    preferred_teacher_id: Optional[UUID] = None
    preferred_day: Optional[int] = Field(None, ge=0, le=6)
    preferred_time: Optional[time] = None
    preferred_duration: Optional[Literal[30, 45, 60]] = None
    priority: Optional[int] = None
    notes: Optional[str] = Field(None, max_length=1000)


class WaitlistEntryResponse(WaitlistEntryBase):
    """Schema for WaitlistEntry response."""
    
    id: UUID
    school_id: UUID
    status: Literal["waiting", "available", "notified", "converted", "expired", "cancelled"]
    requested_at: datetime
    available_slot_id: Optional[UUID] = None
    notified_at: Optional[datetime] = None
    converted_by_id: Optional[UUID] = None
    converted_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WaitlistEntryWithDetails(WaitlistEntryResponse):
    """Schema for WaitlistEntry with related details."""
    
    student_name: str
    course_name: str
    preferred_teacher_name: Optional[str] = None
    available_slot_date: Optional[datetime] = None
    converted_by_name: Optional[str] = None
    wait_days: Optional[int] = None  # Days since requested


class WaitlistEntryListResponse(BaseModel):
    """Schema for paginated WaitlistEntry list."""
    
    items: list[WaitlistEntryResponse]
    total: int
    page: int
    per_page: int
    pages: int


class WaitlistMarkAvailableRequest(BaseModel):
    """Schema for marking waitlist entry as available."""
    
    available_slot_id: UUID = Field(..., description="Available lesson slot ID")
    notes: Optional[str] = Field(None, max_length=500, description="Notes about availability")


class WaitlistConvertRequest(BaseModel):
    """Schema for converting waitlist to enrollment."""
    
    lesson_id: Optional[UUID] = Field(None, description="Lesson to enroll in (if different from available_slot)")
    create_contract: bool = Field(default=True, description="Create new contract")
    contract_start_date: Optional[datetime] = Field(None, description="Contract start date")
    notes: Optional[str] = Field(None, max_length=500, description="Conversion notes")


class WaitlistConvertResponse(BaseModel):
    """Schema for waitlist conversion response."""
    
    success: bool
    message: str
    enrollment_id: Optional[UUID] = None
    contract_id: Optional[UUID] = None
    lesson_id: Optional[UUID] = None


class WaitlistAvailableSlot(BaseModel):
    """Schema for available slot information."""
    
    lesson_id: UUID
    teacher_id: UUID
    teacher_name: str
    room_id: UUID
    room_name: str
    date: datetime
    start_time: time
    end_time: time
    duration: int
    capacity_remaining: int


class WaitlistAvailableSlotsResponse(BaseModel):
    """Schema for available slots response."""
    
    slots: list[WaitlistAvailableSlot]
    total: int
    course_id: UUID
    course_name: str


class WaitlistStats(BaseModel):
    """Schema for waitlist statistics."""

    total_entries: int
    waiting_count: int
    available_count: int
    notified_count: int
    converted_count: int
    expired_count: int
    cancelled_count: int
    average_wait_days: Optional[float] = None
    conversion_rate: Optional[float] = None  # Percentage
    average_priority: Optional[float] = None  # Average priority of active entries
    by_course: dict[str, int] = Field(default_factory=dict)
