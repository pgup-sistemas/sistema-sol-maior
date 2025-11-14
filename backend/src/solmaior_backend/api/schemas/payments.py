"""Payment module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional, List
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, validator


# Contract Schemas
class ContractBase(BaseModel):
    """Base contract schema."""
    student_id: uuid.UUID = Field(..., description="Student ID")
    guardian_id: uuid.UUID = Field(..., description="Guardian ID (financial responsible)")
    plan_type: str = Field(..., description="Plan type")
    billing_cycle: str = Field(..., description="Billing cycle")
    monthly_amount: Decimal = Field(..., gt=0, description="Monthly amount")
    lessons_per_month: int = Field(..., gt=0, description="Number of lessons per month")
    lesson_duration: int = Field(default=60, gt=0, description="Lesson duration in minutes")
    start_date: date = Field(..., description="Contract start date")
    end_date: Optional[date] = Field(None, description="Contract end date")
    trial_end_date: Optional[date] = Field(None, description="Trial period end date")
    auto_renew: bool = Field(default=True, description="Auto-renewal enabled")
    status: str = Field(default="draft", description="Contract status")
    notes: Optional[str] = Field(None, max_length=2000, description="Contract notes")
    terms_accepted: bool = Field(default=False, description="Terms accepted")
    terms_accepted_at: Optional[datetime] = Field(None, description="Terms acceptance timestamp")
    cancellation_reason: Optional[str] = Field(None, description="Cancellation reason")
    cancellation_date: Optional[date] = Field(None, description="Cancellation date")

    @validator('plan_type')
    def validate_plan_type(cls, v):
        allowed_plans = ['basic', 'standard', 'premium', 'intensive', 'custom']
        if v not in allowed_plans:
            raise ValueError(f'Plan type must be one of: {allowed_plans}')
        return v

    @validator('billing_cycle')
    def validate_billing_cycle(cls, v):
        allowed_cycles = ['monthly', 'quarterly', 'semiannual', 'annual']
        if v not in allowed_cycles:
            raise ValueError(f'Billing cycle must be one of: {allowed_cycles}')
        return v

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['draft', 'active', 'suspended', 'cancelled', 'expired', 'terminated']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    @validator('end_date')
    def validate_date_order(cls, v, values):
        if v and 'start_date' in values and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v

    @validator('trial_end_date')
    def validate_trial_date(cls, v, values):
        if v and 'start_date' in values and v <= values['start_date']:
            raise ValueError('Trial end date must be after start date')
        return v

    model_config = ConfigDict(extra="forbid")


class ContractCreate(ContractBase):
    """Contract creation schema."""
    pass


class ContractUpdate(BaseModel):
    """Contract update schema."""
    plan_type: Optional[str] = None
    billing_cycle: Optional[str] = None
    monthly_amount: Optional[Decimal] = Field(None, gt=0)
    lessons_per_month: Optional[int] = Field(None, gt=0)
    lesson_duration: Optional[int] = Field(None, gt=0)
    end_date: Optional[date] = None
    trial_end_date: Optional[date] = None
    auto_renew: Optional[bool] = None
    status: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=2000)
    terms_accepted: Optional[bool] = None
    terms_accepted_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    cancellation_date: Optional[date] = None

    @validator('plan_type')
    def validate_plan_type(cls, v):
        if v is not None:
            allowed_plans = ['basic', 'standard', 'premium', 'intensive', 'custom']
            if v not in allowed_plans:
                raise ValueError(f'Plan type must be one of: {allowed_plans}')
        return v

    @validator('billing_cycle')
    def validate_billing_cycle(cls, v):
        if v is not None:
            allowed_cycles = ['monthly', 'quarterly', 'semiannual', 'annual']
            if v not in allowed_cycles:
                raise ValueError(f'Billing cycle must be one of: {allowed_cycles}')
        return v

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['draft', 'active', 'suspended', 'cancelled', 'expired', 'terminated']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class ContractResponse(ContractBase):
    """Contract response schema."""
    id: uuid.UUID = Field(..., description="Contract ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    contract_number: str = Field(..., description="Contract number")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class ContractWithDetails(ContractResponse):
    """Contract response with related entities."""
    student: dict = Field(..., description="Student information")
    guardian: dict = Field(..., description="Guardian information")
    invoices: List[dict] = Field(default=[], description="Associated invoices")
    payments: List[dict] = Field(default=[], description="Associated payments")

    model_config = ConfigDict(from_attributes=True)


class ContractListResponse(BaseModel):
    """Contract list response schema."""
    items: List[ContractResponse] = Field(..., description="Contract list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Invoice Schemas
class InvoiceBase(BaseModel):
    """Base invoice schema."""
    contract_id: uuid.UUID = Field(..., description="Contract ID")
    invoice_number: str = Field(..., description="Invoice number")
    issue_date: date = Field(..., description="Issue date")
    due_date: date = Field(..., description="Due date")
    period_start: date = Field(..., description="Billing period start")
    period_end: date = Field(..., description="Billing period end")
    amount: Decimal = Field(..., gt=0, description="Invoice amount")
    tax_amount: Decimal = Field(default=Decimal("0.00"), ge=0, description="Tax amount")
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0, description="Discount amount")
    total_amount: Decimal = Field(..., gt=0, description="Total amount")
    status: str = Field(default="pending", description="Invoice status")
    description: Optional[str] = Field(None, max_length=1000, description="Invoice description")
    payment_instructions: Optional[str] = Field(None, max_length=2000, description="Payment instructions")
    notes: Optional[str] = Field(None, max_length=2000, description="Internal notes")
    sent_at: Optional[datetime] = Field(None, description="When invoice was sent")
    reminder_sent: bool = Field(default=False, description="Reminder sent")
    last_reminder_at: Optional[datetime] = Field(None, description="Last reminder timestamp")

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['draft', 'pending', 'sent', 'paid', 'overdue', 'cancelled', 'refunded']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    @validator('due_date')
    def validate_due_date(cls, v, values):
        if 'issue_date' in values and v <= values['issue_date']:
            raise ValueError('Due date must be after issue date')
        return v

    @validator('period_end')
    def validate_period_order(cls, v, values):
        if 'period_start' in values and v <= values['period_start']:
            raise ValueError('Period end must be after period start')
        return v

    model_config = ConfigDict(extra="forbid")


class InvoiceCreate(InvoiceBase):
    """Invoice creation schema."""
    pass


class InvoiceUpdate(BaseModel):
    """Invoice update schema."""
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    amount: Optional[Decimal] = Field(None, gt=0)
    tax_amount: Optional[Decimal] = Field(None, ge=0)
    discount_amount: Optional[Decimal] = Field(None, ge=0)
    total_amount: Optional[Decimal] = Field(None, gt=0)
    status: Optional[str] = None
    description: Optional[str] = Field(None, max_length=1000)
    payment_instructions: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=2000)
    sent_at: Optional[datetime] = None
    reminder_sent: Optional[bool] = None
    last_reminder_at: Optional[datetime] = None

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['draft', 'pending', 'sent', 'paid', 'overdue', 'cancelled', 'refunded']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class InvoiceResponse(InvoiceBase):
    """Invoice response schema."""
    id: uuid.UUID = Field(..., description="Invoice ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class InvoiceWithDetails(InvoiceResponse):
    """Invoice response with related entities."""
    contract: dict = Field(..., description="Contract information")
    payments: List[dict] = Field(default=[], description="Associated payments")

    model_config = ConfigDict(from_attributes=True)


class InvoiceListResponse(BaseModel):
    """Invoice list response schema."""
    items: List[InvoiceResponse] = Field(..., description="Invoice list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Payment Schemas
class PaymentBase(BaseModel):
    """Base payment schema."""
    invoice_id: uuid.UUID = Field(..., description="Invoice ID")
    amount: Decimal = Field(..., gt=0, description="Payment amount")
    payment_method: str = Field(..., description="Payment method")
    payment_date: date = Field(..., description="Payment date")
    status: str = Field(default="pending", description="Payment status")
    transaction_id: Optional[str] = Field(None, max_length=200, description="Transaction ID")
    gateway: Optional[str] = Field(None, max_length=50, description="Payment gateway")
    gateway_response: Optional[str] = Field(None, max_length=2000, description="Gateway response")
    notes: Optional[str] = Field(None, max_length=1000, description="Payment notes")
    processed_at: Optional[datetime] = Field(None, description="Processing timestamp")
    confirmed_at: Optional[datetime] = Field(None, description="Confirmation timestamp")

    @validator('payment_method')
    def validate_payment_method(cls, v):
        allowed_methods = ['cash', 'credit_card', 'debit_card', 'bank_transfer', 'pix', 'check', 'other']
        if v not in allowed_methods:
            raise ValueError(f'Payment method must be one of: {allowed_methods}')
        return v

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['pending', 'processing', 'completed', 'failed', 'cancelled', 'refunded']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class PaymentCreate(PaymentBase):
    """Payment creation schema."""
    pass


class PaymentUpdate(BaseModel):
    """Payment update schema."""
    amount: Optional[Decimal] = Field(None, gt=0)
    payment_method: Optional[str] = None
    payment_date: Optional[date] = None
    status: Optional[str] = None
    transaction_id: Optional[str] = Field(None, max_length=200)
    gateway: Optional[str] = Field(None, max_length=50)
    gateway_response: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=1000)
    processed_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None

    @validator('payment_method')
    def validate_payment_method(cls, v):
        if v is not None:
            allowed_methods = ['cash', 'credit_card', 'debit_card', 'bank_transfer', 'pix', 'check', 'other']
            if v not in allowed_methods:
                raise ValueError(f'Payment method must be one of: {allowed_methods}')
        return v

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['pending', 'processing', 'completed', 'failed', 'cancelled', 'refunded']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class PaymentResponse(PaymentBase):
    """Payment response schema."""
    id: uuid.UUID = Field(..., description="Payment ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class PaymentWithDetails(PaymentResponse):
    """Payment response with related entities."""
    invoice: dict = Field(..., description="Invoice information")
    contract: dict = Field(..., description="Contract information")

    model_config = ConfigDict(from_attributes=True)


class PaymentListResponse(BaseModel):
    """Payment list response schema."""
    items: List[PaymentResponse] = Field(..., description="Payment list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Renewal Schemas
class RenewalBase(BaseModel):
    """Base renewal schema."""
    contract_id: uuid.UUID = Field(..., description="Contract ID")
    renewal_type: str = Field(..., description="Renewal type")
    new_plan_type: Optional[str] = Field(None, description="New plan type")
    new_monthly_amount: Optional[Decimal] = Field(None, gt=0, description="New monthly amount")
    new_lessons_per_month: Optional[int] = Field(None, gt=0, description="New lessons per month")
    new_billing_cycle: Optional[str] = Field(None, description="New billing cycle")
    new_end_date: Optional[date] = Field(None, description="New contract end date")
    effective_date: date = Field(..., description="Renewal effective date")
    status: str = Field(default="pending", description="Renewal status")
    notes: Optional[str] = Field(None, max_length=2000, description="Renewal notes")
    processed_at: Optional[datetime] = Field(None, description="Processing timestamp")
    approved_by: Optional[uuid.UUID] = Field(None, description="Approved by user ID")

    @validator('renewal_type')
    def validate_renewal_type(cls, v):
        allowed_types = ['auto_renewal', 'manual_renewal', 'plan_change', 'upgrade', 'downgrade', 'extension']
        if v not in allowed_types:
            raise ValueError(f'Renewal type must be one of: {allowed_types}')
        return v

    @validator('new_plan_type')
    def validate_new_plan_type(cls, v):
        if v is not None:
            allowed_plans = ['basic', 'standard', 'premium', 'intensive', 'custom']
            if v not in allowed_plans:
                raise ValueError(f'New plan type must be one of: {allowed_plans}')
        return v

    @validator('new_billing_cycle')
    def validate_new_billing_cycle(cls, v):
        if v is not None:
            allowed_cycles = ['monthly', 'quarterly', 'semiannual', 'annual']
            if v not in allowed_cycles:
                raise ValueError(f'New billing cycle must be one of: {allowed_cycles}')
        return v

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['pending', 'approved', 'processed', 'cancelled', 'rejected']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class RenewalCreate(RenewalBase):
    """Renewal creation schema."""
    pass


class RenewalUpdate(BaseModel):
    """Renewal update schema."""
    renewal_type: Optional[str] = None
    new_plan_type: Optional[str] = None
    new_monthly_amount: Optional[Decimal] = Field(None, gt=0)
    new_lessons_per_month: Optional[int] = Field(None, gt=0)
    new_billing_cycle: Optional[str] = None
    new_end_date: Optional[date] = None
    effective_date: Optional[date] = None
    status: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=2000)
    processed_at: Optional[datetime] = None
    approved_by: Optional[uuid.UUID] = None

    @validator('renewal_type')
    def validate_renewal_type(cls, v):
        if v is not None:
            allowed_types = ['auto_renewal', 'manual_renewal', 'plan_change', 'upgrade', 'downgrade', 'extension']
            if v not in allowed_types:
                raise ValueError(f'Renewal type must be one of: {allowed_types}')
        return v

    @validator('new_plan_type')
    def validate_new_plan_type(cls, v):
        if v is not None:
            allowed_plans = ['basic', 'standard', 'premium', 'intensive', 'custom']
            if v not in allowed_plans:
                raise ValueError(f'New plan type must be one of: {allowed_plans}')
        return v

    @validator('new_billing_cycle')
    def validate_new_billing_cycle(cls, v):
        if v is not None:
            allowed_cycles = ['monthly', 'quarterly', 'semiannual', 'annual']
            if v not in allowed_cycles:
                raise ValueError(f'New billing cycle must be one of: {allowed_cycles}')
        return v

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['pending', 'approved', 'processed', 'cancelled', 'rejected']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class RenewalResponse(RenewalBase):
    """Renewal response schema."""
    id: uuid.UUID = Field(..., description="Renewal ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class RenewalWithDetails(RenewalResponse):
    """Renewal response with related entities."""
    contract: dict = Field(..., description="Contract information")
    approved_by_user: Optional[dict] = Field(None, description="User who approved")

    model_config = ConfigDict(from_attributes=True)


class RenewalListResponse(BaseModel):
    """Renewal list response schema."""
    items: List[RenewalResponse] = Field(..., description="Renewal list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Search and Filter Schemas
class ContractSearchRequest(BaseModel):
    """Contract search request schema."""
    query: Optional[str] = Field(None, min_length=2, description="Search query")
    student_id: Optional[uuid.UUID] = Field(None, description="Filter by student")
    guardian_id: Optional[uuid.UUID] = Field(None, description="Filter by guardian")
    plan_type: Optional[str] = Field(None, description="Filter by plan type")
    status: Optional[str] = Field(None, description="Filter by status")
    date_from: Optional[date] = Field(None, description="Start date filter")
    date_to: Optional[date] = Field(None, description="End date filter")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


class InvoiceSearchRequest(BaseModel):
    """Invoice search request schema."""
    contract_id: Optional[uuid.UUID] = Field(None, description="Filter by contract")
    status: Optional[str] = Field(None, description="Filter by status")
    date_from: Optional[date] = Field(None, description="Issue date filter")
    date_to: Optional[date] = Field(None, description="Issue date filter")
    due_from: Optional[date] = Field(None, description="Due date filter")
    due_to: Optional[date] = Field(None, description="Due date filter")
    overdue_only: bool = Field(default=False, description="Only overdue invoices")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


class PaymentSearchRequest(BaseModel):
    """Payment search request schema."""
    invoice_id: Optional[uuid.UUID] = Field(None, description="Filter by invoice")
    contract_id: Optional[uuid.UUID] = Field(None, description="Filter by contract")
    payment_method: Optional[str] = Field(None, description="Filter by payment method")
    status: Optional[str] = Field(None, description="Filter by status")
    date_from: Optional[date] = Field(None, description="Payment date filter")
    date_to: Optional[date] = Field(None, description="Payment date filter")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


# Statistics Schemas
class PaymentStats(BaseModel):
    """Payment statistics schema."""
    total_contracts: int = Field(..., description="Total contracts")
    active_contracts: int = Field(..., description="Active contracts")
    total_invoices: int = Field(..., description="Total invoices")
    paid_invoices: int = Field(..., description="Paid invoices")
    overdue_invoices: int = Field(..., description="Overdue invoices")
    total_payments: Decimal = Field(..., description="Total payments amount")
    pending_amount: Decimal = Field(..., description="Pending payment amount")
    overdue_amount: Decimal = Field(..., description="Overdue amount")
    monthly_revenue: Decimal = Field(..., description="Monthly recurring revenue")
    average_contract_value: Decimal = Field(..., description="Average contract value")

    model_config = ConfigDict(from_attributes=True)


class ContractPaymentSummary(BaseModel):
    """Contract payment summary schema."""
    contract_id: uuid.UUID = Field(..., description="Contract ID")
    total_billed: Decimal = Field(..., description="Total billed amount")
    total_paid: Decimal = Field(..., description="Total paid amount")
    balance_due: Decimal = Field(..., description="Balance due")
    last_payment_date: Optional[date] = Field(None, description="Last payment date")
    next_due_date: Optional[date] = Field(None, description="Next due date")
    payment_status: str = Field(..., description="Overall payment status")
    overdue_days: int = Field(default=0, description="Days overdue")

    model_config = ConfigDict(from_attributes=True)


# Bulk Operations Schemas
class BulkInvoiceGenerate(BaseModel):
    """Bulk invoice generation schema."""
    contract_ids: List[uuid.UUID] = Field(..., description="List of contract IDs")
    billing_period: str = Field(..., description="Billing period (YYYY-MM)")
    due_days: int = Field(default=10, ge=1, description="Days until due")
    description: Optional[str] = Field(None, description="Invoice description")

    model_config = ConfigDict(extra="forbid")


class PaymentProcessingRequest(BaseModel):
    """Payment processing request schema."""
    invoice_id: uuid.UUID = Field(..., description="Invoice ID")
    payment_method: str = Field(..., description="Payment method")
    amount: Optional[Decimal] = Field(None, description="Payment amount (partial or full)")
    transaction_id: Optional[str] = Field(None, description="Transaction ID")
    gateway: Optional[str] = Field(None, description="Payment gateway")
    notes: Optional[str] = Field(None, description="Payment notes")

    @validator('payment_method')
    def validate_payment_method(cls, v):
        allowed_methods = ['cash', 'credit_card', 'debit_card', 'bank_transfer', 'pix', 'check', 'other']
        if v not in allowed_methods:
            raise ValueError(f'Payment method must be one of: {allowed_methods}')
        return v

    model_config = ConfigDict(extra="forbid")
