"""Pydantic schemas for Subscription and PaymentPlan models."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ===== PAYMENT PLAN SCHEMAS =====


class PaymentPlanBase(BaseModel):
    """Base schema for PaymentPlan."""
    
    name: str = Field(..., max_length=100, description="Plan name")
    description: Optional[str] = Field(None, description="Plan description")
    billing_cycle: Literal["monthly", "quarterly", "semiannual", "annual"] = Field(
        default="monthly",
        description="Billing cycle"
    )
    amount: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="Plan amount")
    setup_fee: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="One-time setup fee"
    )
    is_active: bool = Field(default=True, description="Whether plan is active")


class PaymentPlanCreate(PaymentPlanBase):
    """Schema for creating a PaymentPlan."""
    pass


class PaymentPlanUpdate(BaseModel):
    """Schema for updating a PaymentPlan."""
    
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    billing_cycle: Optional[Literal["monthly", "quarterly", "semiannual", "annual"]] = None
    amount: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    setup_fee: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    is_active: Optional[bool] = None


class PaymentPlanResponse(PaymentPlanBase):
    """Schema for PaymentPlan response."""
    
    id: UUID
    school_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentPlanListResponse(BaseModel):
    """Schema for paginated PaymentPlan list."""
    
    items: list[PaymentPlanResponse]
    total: int
    page: int
    per_page: int
    pages: int


# ===== SUBSCRIPTION SCHEMAS =====


class SubscriptionBase(BaseModel):
    """Base schema for Subscription."""
    
    student_id: UUID = Field(..., description="Student ID")
    contract_id: UUID = Field(..., description="Contract ID")
    plan_id: UUID = Field(..., description="Payment plan ID")
    billing_cycle: Literal["monthly", "quarterly", "semiannual", "annual"] = Field(
        default="monthly",
        description="Billing cycle"
    )
    amount: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="Subscription amount")
    start_date: date = Field(..., description="Start date")
    next_billing_date: date = Field(..., description="Next billing date")
    trial_end_date: Optional[date] = Field(None, description="Trial end date")
    auto_renew: bool = Field(default=True, description="Auto-renewal enabled")


class SubscriptionCreate(SubscriptionBase):
    """Schema for creating a Subscription."""
    pass


class SubscriptionUpdate(BaseModel):
    """Schema for updating a Subscription."""
    
    plan_id: Optional[UUID] = None
    billing_cycle: Optional[Literal["monthly", "quarterly", "semiannual", "annual"]] = None
    amount: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    next_billing_date: Optional[date] = None
    trial_end_date: Optional[date] = None
    auto_renew: Optional[bool] = None


class SubscriptionResponse(SubscriptionBase):
    """Schema for Subscription response."""
    
    id: UUID
    school_id: UUID
    status: Literal["active", "suspended", "cancelled", "pending"]
    last_billing_date: Optional[date] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubscriptionWithDetails(SubscriptionResponse):
    """Schema for Subscription with related entities."""
    
    student_name: Optional[str] = None
    plan_name: Optional[str] = None
    contract_number: Optional[str] = None


class SubscriptionListResponse(BaseModel):
    """Schema for paginated Subscription list."""
    
    items: list[SubscriptionResponse]
    total: int
    page: int
    per_page: int
    pages: int


class SubscriptionCancelRequest(BaseModel):
    """Schema for cancelling a subscription."""
    
    cancellation_reason: str = Field(..., min_length=10, max_length=500, description="Reason for cancellation")
    immediate: bool = Field(
        default=False,
        description="Cancel immediately or at end of billing period"
    )


class SubscriptionSuspendRequest(BaseModel):
    """Schema for suspending a subscription."""
    
    reason: str = Field(..., min_length=10, max_length=500, description="Reason for suspension")
    suspend_until: Optional[date] = Field(None, description="Auto-resume date")


class SubscriptionResumeRequest(BaseModel):
    """Schema for resuming a subscription."""
    
    notes: Optional[str] = Field(None, max_length=500, description="Notes about resumption")
