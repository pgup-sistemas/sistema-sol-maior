"""Pydantic schemas for Certificate model."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CertificateBase(BaseModel):
    """Base schema for Certificate."""
    
    student_id: UUID = Field(..., description="Student ID")
    course_id: UUID = Field(..., description="Course ID")
    issue_date: date = Field(..., description="Issue date")
    code: str = Field(..., max_length=50, description="Unique certificate code")
    hours_completed: int = Field(default=0, ge=0, description="Hours completed")
    grade: Optional[Decimal] = Field(
        None,
        ge=0,
        le=10,
        max_digits=4,
        decimal_places=2,
        description="Final grade (0-10)"
    )
    template_used: Optional[str] = Field(None, max_length=100, description="Template name used")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")


class CertificateCreate(CertificateBase):
    """Schema for creating a Certificate."""
    
    generate_pdf: bool = Field(default=True, description="Auto-generate PDF")
    send_email: bool = Field(default=True, description="Send via email to student/guardian")


class CertificateUpdate(BaseModel):
    """Schema for updating a Certificate."""
    
    hours_completed: Optional[int] = Field(None, ge=0)
    grade: Optional[Decimal] = Field(None, ge=0, le=10, max_digits=4, decimal_places=2)
    notes: Optional[str] = Field(None, max_length=1000)
    pdf_file_url: Optional[str] = Field(None, max_length=500)


class CertificateResponse(CertificateBase):
    """Schema for Certificate response."""
    
    id: UUID
    school_id: UUID
    validation_url: Optional[str] = None
    pdf_file_url: str
    issued_by_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CertificateWithDetails(CertificateResponse):
    """Schema for Certificate with details."""
    
    student_name: str
    course_name: str
    issued_by_name: str
    school_name: str
    school_logo_url: Optional[str] = None


class CertificateListResponse(BaseModel):
    """Schema for paginated Certificate list."""
    
    items: list[CertificateResponse]
    total: int
    page: int
    per_page: int
    pages: int


class CertificateValidationResponse(BaseModel):
    """Schema for certificate validation response."""
    
    valid: bool
    certificate: Optional[CertificateWithDetails] = None
    message: str


class CertificateGenerateRequest(BaseModel):
    """Schema for generating certificate PDF."""
    
    template: Optional[str] = Field(None, max_length=100, description="Template to use")
    include_qr_code: bool = Field(default=True, description="Include QR code for validation")
    language: str = Field(default="pt_BR", description="Certificate language")


class CertificateStats(BaseModel):
    """Schema for certificate statistics."""
    
    total_issued: int
    by_course: dict[str, int] = Field(default_factory=dict)
    by_year: dict[int, int] = Field(default_factory=dict)
    average_grade: Optional[Decimal] = None
    average_hours: Optional[float] = None
