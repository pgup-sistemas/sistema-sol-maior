"""Pydantic schemas for Recital and RecitalParticipant models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, field_validator


# ===== RECITAL PARTICIPANT SCHEMAS =====


class RecitalParticipantBase(BaseModel):
    """Base schema for RecitalParticipant."""
    
    student_id: UUID = Field(..., description="Student ID")
    guardian_id: Optional[UUID] = Field(None, description="Guardian ID")
    performance_type: Literal["solo", "group", "ensemble"] = Field(
        default="solo",
        description="Type of performance"
    )
    performance_order: Optional[int] = Field(None, ge=1, description="Performance order in program")
    piece_title: Optional[str] = Field(None, max_length=255, description="Piece title")
    piece_composer: Optional[str] = Field(None, max_length=255, description="Composer name")
    additional_fee: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Additional fee for this participant"
    )
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")


class RecitalParticipantCreate(RecitalParticipantBase):
    """Schema for creating a RecitalParticipant."""
    pass


class RecitalParticipantUpdate(BaseModel):
    """Schema for updating a RecitalParticipant."""
    
    performance_type: Optional[Literal["solo", "group", "ensemble"]] = None
    performance_order: Optional[int] = Field(None, ge=1)
    piece_title: Optional[str] = Field(None, max_length=255)
    piece_composer: Optional[str] = Field(None, max_length=255)
    additional_fee: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    payment_status: Optional[Literal["pending", "paid", "exempt", "refunded"]] = None
    notes: Optional[str] = Field(None, max_length=1000)


class RecitalParticipantResponse(RecitalParticipantBase):
    """Schema for RecitalParticipant response."""
    
    id: UUID
    recital_id: UUID
    confirmation_status: Literal["invited", "confirmed", "declined", "waitlist"]
    confirmed_at: Optional[datetime] = None
    payment_status: Literal["pending", "paid", "exempt", "refunded"]
    payment_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecitalParticipantWithDetails(RecitalParticipantResponse):
    """Schema for RecitalParticipant with details."""
    
    student_name: str
    guardian_name: Optional[str] = None
    student_age: Optional[int] = None


# ===== RECITAL SCHEMAS =====


class RecitalBase(BaseModel):
    """Base schema for Recital."""
    
    title: str = Field(..., max_length=255, description="Recital title")
    description: Optional[str] = Field(None, description="Recital description")
    date: datetime = Field(..., description="Recital date and time")
    location: str = Field(..., max_length=255, description="Location name")
    address: Optional[str] = Field(None, description="Full address")
    type: Literal["individual", "group", "mixed"] = Field(
        default="mixed",
        description="Recital type"
    )
    capacity: Optional[int] = Field(None, gt=0, description="Maximum capacity")
    base_fee: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Base registration fee"
    )
    registration_deadline: Optional[datetime] = Field(
        None,
        description="Registration deadline"
    )
    poster_url: Optional[str] = Field(None, max_length=500, description="Poster image URL")
    program_pdf_url: Optional[str] = Field(None, max_length=500, description="Program PDF URL")
    
    @field_validator('registration_deadline')
    @classmethod
    def validate_deadline(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """Ensure deadline is before recital date."""
        if v and 'date' in info.data and v >= info.data['date']:
            raise ValueError('registration_deadline must be before recital date')
        return v


class RecitalCreate(RecitalBase):
    """Schema for creating a Recital."""
    pass


class RecitalUpdate(BaseModel):
    """Schema for updating a Recital."""
    
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    date: Optional[datetime] = None
    location: Optional[str] = Field(None, max_length=255)
    address: Optional[str] = None
    type: Optional[Literal["individual", "group", "mixed"]] = None
    capacity: Optional[int] = Field(None, gt=0)
    base_fee: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    registration_deadline: Optional[datetime] = None
    status: Optional[Literal["draft", "published", "registrations_open", "registrations_closed", "completed", "cancelled"]] = None
    poster_url: Optional[str] = Field(None, max_length=500)
    program_pdf_url: Optional[str] = Field(None, max_length=500)


class RecitalResponse(RecitalBase):
    """Schema for Recital response."""
    
    id: UUID
    school_id: UUID
    status: Literal["draft", "published", "registrations_open", "registrations_closed", "completed", "cancelled"]
    created_by_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecitalWithParticipants(RecitalResponse):
    """Schema for Recital with participants."""
    
    participants: list[RecitalParticipantResponse] = Field(default_factory=list)
    participants_count: int = 0
    confirmed_count: int = 0
    pending_count: int = 0


class RecitalWithDetails(RecitalWithParticipants):
    """Schema for Recital with full details."""
    
    created_by_name: str
    days_until_recital: Optional[int] = None
    is_registration_open: bool = False
    spots_remaining: Optional[int] = None


class RecitalListResponse(BaseModel):
    """Schema for paginated Recital list."""
    
    items: list[RecitalResponse]
    total: int
    page: int
    per_page: int
    pages: int


class RecitalRegisterRequest(BaseModel):
    """Schema for registering a student in recital."""
    
    student_id: UUID
    guardian_id: UUID
    performance_type: Literal["solo", "group", "ensemble"] = "solo"
    piece_title: Optional[str] = Field(None, max_length=255)
    piece_composer: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = Field(None, max_length=500)


class RecitalRegisterResponse(BaseModel):
    """Schema for registration response."""
    
    success: bool
    message: str
    participant_id: Optional[UUID] = None
    payment_required: bool = False
    payment_amount: Optional[Decimal] = None


class RecitalStats(BaseModel):
    """Schema for recital statistics."""

    total_recitals: int
    upcoming_count: int
    past_count: int
    draft_count: int
    published_count: int
    total_participants: int
    average_participants_per_recital: Optional[float] = None
    total_revenue: Decimal = Decimal("0.00")


# ===== CAPACITY AND WAITLIST SCHEMAS =====


class RecitalCapacityInfo(BaseModel):
    """Schema for recital capacity information."""

    recital_id: UUID
    capacity: Optional[int] = None
    confirmed_participants: int
    waitlist_count: int
    available_spots: Optional[int] = None
    is_full: bool
    has_waitlist: bool


class RecitalWaitlistEntry(BaseModel):
    """Schema for waitlist entry."""

    id: UUID
    recital_id: UUID
    student_id: UUID
    guardian_id: Optional[UUID] = None
    status: Literal["waiting", "notified", "converted", "expired", "cancelled"]
    priority: int
    performance_type: Literal["solo", "group", "ensemble"]
    piece_title: Optional[str] = None
    piece_composer: Optional[str] = None
    additional_fee: Decimal
    notified_at: Optional[datetime] = None
    converted_at: Optional[datetime] = None
    converted_to_participant_id: Optional[UUID] = None
    expires_at: Optional[datetime] = None
    notes: Optional[str] = None
    special_requests: Optional[str] = None
    requested_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecitalWaitlistResponse(BaseModel):
    """Schema for waitlist response."""

    entries: list[RecitalWaitlistEntry]
    total: int
    recital_id: UUID
