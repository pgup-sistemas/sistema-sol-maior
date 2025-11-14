"""Pydantic schemas for EnrollmentRenewal model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class EnrollmentRenewalBase(BaseModel):
    """Base schema for EnrollmentRenewal."""
    
    student_id: UUID = Field(..., description="Student ID")
    course_id: UUID = Field(..., description="Course ID")
    previous_contract_id: Optional[UUID] = Field(None, description="Previous contract ID")
    renewal_year: int = Field(..., description="Renewal year")
    renewal_period: Optional[str] = Field(None, max_length=20, description="Renewal period (e.g., '2025-2026')")
    new_monthly_amount: Optional[Decimal] = Field(
        None,
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="New monthly amount"
    )
    discount_offered: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
        description="Discount percentage offered"
    )
    early_bird_discount: bool = Field(
        default=False,
        description="Whether early bird discount applies"
    )
    notes: Optional[str] = Field(None, max_length=1000, description="Notes")


class EnrollmentRenewalCreate(EnrollmentRenewalBase):
    """Schema for creating an EnrollmentRenewal."""
    
    expires_at: Optional[datetime] = Field(None, description="Expiration datetime")


class EnrollmentRenewalBatchCreate(BaseModel):
    """Schema for batch creating renewal invitations."""
    
    renewal_year: int = Field(..., description="Renewal year")
    renewal_period: str = Field(..., max_length=20, description="Renewal period")
    student_ids: Optional[list[UUID]] = Field(
        None,
        description="Specific student IDs (if None, creates for all active students)"
    )
    course_ids: Optional[list[UUID]] = Field(
        None,
        description="Filter by course IDs"
    )
    discount_offered: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2
    )
    early_bird_discount: bool = Field(default=False)
    early_bird_deadline_days: int = Field(default=30, description="Days for early bird discount")
    expiration_days: int = Field(default=60, description="Days until expiration")
    send_notifications: bool = Field(default=True, description="Send email notifications")


class EnrollmentRenewalUpdate(BaseModel):
    """Schema for updating an EnrollmentRenewal."""
    
    new_monthly_amount: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    discount_offered: Optional[Decimal] = Field(None, ge=0, le=100, max_digits=5, decimal_places=2)
    early_bird_discount: Optional[bool] = None
    reserved_lesson_slot_id: Optional[UUID] = None
    notes: Optional[str] = Field(None, max_length=1000)
    expires_at: Optional[datetime] = None


class EnrollmentRenewalResponse(EnrollmentRenewalBase):
    """Schema for EnrollmentRenewal response."""
    
    id: UUID
    school_id: UUID
    status: Literal["pending", "confirmed", "declined", "expired"]
    new_contract_id: Optional[UUID] = None
    sent_at: datetime
    reminder_sent_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    declined_at: Optional[datetime] = None
    confirmed_by_guardian_id: Optional[UUID] = None
    decline_reason: Optional[str] = None
    reserved_lesson_slot_id: Optional[UUID] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnrollmentRenewalWithDetails(EnrollmentRenewalResponse):
    """Schema for EnrollmentRenewal with related details."""
    
    student_name: str
    course_name: str
    previous_contract_number: Optional[str] = None
    new_contract_number: Optional[str] = None
    confirmed_by_guardian_name: Optional[str] = None
    days_until_expiration: Optional[int] = None
    is_early_bird_eligible: bool = False


class EnrollmentRenewalListResponse(BaseModel):
    """Schema for paginated EnrollmentRenewal list."""
    
    items: list[EnrollmentRenewalResponse]
    total: int
    page: int
    per_page: int
    pages: int


class EnrollmentRenewalConfirmRequest(BaseModel):
    """Schema for confirming a renewal (by guardian)."""
    
    guardian_id: UUID = Field(..., description="Guardian ID confirming")
    accept_new_terms: bool = Field(..., description="Accept new terms and conditions")
    preferred_lesson_slot_id: Optional[UUID] = Field(
        None,
        description="Preferred lesson slot (if different from reserved)"
    )
    notes: Optional[str] = Field(None, max_length=500)


class EnrollmentRenewalDeclineRequest(BaseModel):
    """Schema for declining a renewal."""
    
    decline_reason: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Reason for declining"
    )
    
class EnrollmentRenewalRemindRequest(BaseModel):
    """Schema for sending renewal reminder."""
    
    custom_message: Optional[str] = Field(None, max_length=1000, description="Custom reminder message")
    send_via: list[Literal["email", "sms", "whatsapp"]] = Field(
        default=["email"],
        description="Channels to send reminder"
    )


class EnrollmentRenewalBatchResult(BaseModel):
    """Schema for batch renewal creation result."""
    
    success: bool
    created_count: int
    failed_count: int
    renewals_created: list[UUID] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class RenewalStats(BaseModel):
    """Schema for renewal statistics."""
    
    renewal_year: int
    total_sent: int
    pending_count: int
    confirmed_count: int
    declined_count: int
    expired_count: int
    confirmation_rate: Optional[float] = None  # Percentage
    decline_rate: Optional[float] = None  # Percentage
    average_days_to_confirm: Optional[float] = None
    early_bird_count: int = 0
    projected_revenue: Decimal = Decimal("0.00")
    confirmed_revenue: Decimal = Decimal("0.00")
    pending_revenue: Decimal = Decimal("0.00")
    by_course: dict[str, dict] = Field(default_factory=dict)


class RenewalProjection(BaseModel):
    """Schema for renewal financial projection."""
    
    renewal_year: int
    total_students_active: int
    expected_renewals: int
    confirmed_renewals: int
    pending_renewals: int
    declined_renewals: int
    projected_revenue_best: Decimal
    projected_revenue_realistic: Decimal
    projected_revenue_worst: Decimal
    confirmed_revenue: Decimal
    churn_rate: Optional[float] = None
