"""Pydantic schemas for Invoice and InvoiceItem models."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, field_validator


# ===== INVOICE ITEM SCHEMAS =====


class InvoiceItemBase(BaseModel):
    """Base schema for InvoiceItem."""

    description: str = Field(..., max_length=255, description="Item description")
    quantity: int = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="Unit price")


class InvoiceItemCreate(InvoiceItemBase):
    """Schema for creating an InvoiceItem."""
    pass


class InvoiceItemResponse(InvoiceItemBase):
    """Schema for InvoiceItem response."""
    
    id: UUID
    invoice_id: UUID
    total: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ===== INVOICE SCHEMAS =====


class InvoiceBase(BaseModel):
    """Base schema for Invoice."""
    
    student_id: UUID = Field(..., description="Student ID")
    invoice_number: str = Field(..., max_length=50, description="Invoice number")
    issue_date: date = Field(..., description="Issue date")
    due_date: date = Field(..., description="Due date")
    subtotal: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="Subtotal")
    discount: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Discount amount"
    )
    taxes: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Tax amount"
    )
    notes: Optional[str] = Field(None, description="Invoice notes")

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v: date, info) -> date:
        """Ensure due_date is not before issue_date."""
        if 'issue_date' in info.data and v < info.data['issue_date']:
            raise ValueError('due_date must be on or after issue_date')
        return v


class InvoiceCreate(BaseModel):
    """Schema for creating an Invoice."""

    student_id: UUID
    invoice_number: Optional[str] = Field(None, max_length=50)
    issue_date: date
    due_date: date
    discount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    taxes: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    notes: Optional[str] = None
    items: list[InvoiceItemCreate] = Field(..., min_length=1, description="Invoice items")
    
    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v: date, info) -> date:
        """Ensure due_date is not before issue_date."""
        if 'issue_date' in info.data and v < info.data['issue_date']:
            raise ValueError('due_date must be on or after issue_date')
        return v


class InvoiceUpdate(BaseModel):
    """Schema for updating an Invoice."""
    
    due_date: Optional[date] = None
    discount: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    taxes: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    status: Optional[Literal["draft", "sent", "paid", "overdue", "cancelled"]] = None
    pdf_url: Optional[str] = Field(None, max_length=500)
    payment_id: Optional[UUID] = None
    notes: Optional[str] = None


class InvoiceResponse(InvoiceBase):
    """Schema for Invoice response."""
    
    id: UUID
    school_id: UUID
    status: Literal["draft", "sent", "paid", "overdue", "cancelled"]
    total: Decimal
    pdf_url: Optional[str] = None
    payment_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InvoiceWithItems(InvoiceResponse):
    """Schema for Invoice with items."""
    
    items: list[InvoiceItemResponse] = []


class InvoiceWithDetails(InvoiceWithItems):
    """Schema for Invoice with all related details."""
    
    student_name: Optional[str] = None
    payment_status: Optional[str] = None
    items_count: int = 0


class InvoiceListResponse(BaseModel):
    """Schema for paginated Invoice list."""
    
    items: list[InvoiceResponse]
    total: int
    page: int
    per_page: int
    pages: int


class InvoiceSendRequest(BaseModel):
    """Schema for sending an invoice."""
    
    email: Optional[str] = Field(None, description="Override recipient email")
    cc_emails: list[str] = Field(default_factory=list, description="CC recipients")
    message: Optional[str] = Field(None, max_length=1000, description="Custom message")
    send_copy_to_school: bool = Field(default=True, description="Send copy to school")


class InvoiceStats(BaseModel):
    """Schema for invoice statistics."""
    
    total_invoices: int
    draft_count: int
    sent_count: int
    paid_count: int
    overdue_count: int
    cancelled_count: int
    total_amount: Decimal
    paid_amount: Decimal
    pending_amount: Decimal
    overdue_amount: Decimal
