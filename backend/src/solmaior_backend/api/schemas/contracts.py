"""Pydantic schemas for contract management endpoints."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

CONTRACT_STATUS_VALUES = {"draft", "pending_signature", "signed", "active", "expired", "cancelled"}


class ContractBase(BaseModel):
    student_id: UUID
    course_id: UUID
    guardian_id: Optional[UUID] = None
    contract_number: Optional[str] = Field(None, max_length=50)
    start_date: date
    end_date: date
    monthly_amount: Decimal = Field(..., ge=0)
    enrollment_fee: Decimal = Field(default=Decimal("0.00"), ge=0)
    material_fee: Decimal = Field(default=Decimal("0.00"), ge=0)
    discount_percentage: Decimal = Field(default=Decimal("0.00"), ge=0)
    discount_reason: Optional[str] = None
    payment_day: int = Field(default=5, ge=1, le=28)
    pdf_document_url: Optional[str] = None
    notes: Optional[str] = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, end_date: date, info: ValidationInfo) -> date:
        if info.data and "start_date" in info.data:
            start_date = info.data["start_date"]
            if start_date and end_date <= start_date:
                raise ValueError("end_date deve ser maior que start_date")
        return end_date


class ContractCreate(ContractBase):
    status: str = "draft"

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        value_lower = value.lower()
        if value_lower not in CONTRACT_STATUS_VALUES:
            raise ValueError("Status de contrato inválido")
        return value_lower


class ContractUpdate(BaseModel):
    guardian_id: Optional[UUID] = None
    contract_number: Optional[str] = Field(None, max_length=50)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    monthly_amount: Optional[Decimal] = Field(None, ge=0)
    enrollment_fee: Optional[Decimal] = Field(None, ge=0)
    material_fee: Optional[Decimal] = Field(None, ge=0)
    discount_percentage: Optional[Decimal] = Field(None, ge=0)
    discount_reason: Optional[str] = None
    payment_day: Optional[int] = Field(None, ge=1, le=28)
    pdf_document_url: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        value_lower = value.lower()
        if value_lower not in CONTRACT_STATUS_VALUES:
            raise ValueError("Status de contrato inválido")
        return value_lower

    @field_validator("end_date")
    @classmethod
    def validate_end_date(cls, end_date: date, info: ValidationInfo) -> date:
        if info.data and "start_date" in info.data:
            start_date = info.data["start_date"]
            if start_date and end_date <= start_date:
                raise ValueError("end_date deve ser maior que start_date")
        return end_date


class ContractSignRequest(BaseModel):
    signed_by: UUID
    ip_address: Optional[str] = Field(None, max_length=45)
    signed_pdf_url: Optional[str] = Field(None, max_length=500)

    model_config = ConfigDict(extra="forbid")


class ContractPDFResponse(BaseModel):
    pdf_document_url: str


class ContractResponse(BaseModel):
    id: UUID
    student_id: UUID
    course_id: UUID
    guardian_id: Optional[UUID] = None
    contract_number: Optional[str] = None
    start_date: date
    end_date: date
    monthly_amount: Decimal
    enrollment_fee: Decimal
    material_fee: Decimal
    discount_percentage: Decimal
    discount_reason: Optional[str] = None
    payment_day: int
    pdf_document_url: Optional[str] = None
    signed_pdf_url: Optional[str] = None
    status: str
    signed_at: Optional[datetime] = None
    signed_by_id: Optional[UUID] = None
    ip_address: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ContractListResponse(BaseModel):
    items: list[ContractResponse]

    model_config = ConfigDict(from_attributes=True)
