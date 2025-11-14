"""Pydantic schemas for guardian resources."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .student_guardians import StudentGuardianResponse


GuardianRelationship = Literal["mother", "father", "guardian", "other"]


class GuardianBase(BaseModel):
    name: str = Field(..., max_length=200)
    relationship: GuardianRelationship = Field(..., description="Tipo de relacionamento (mother, father, guardian, other)")
    cpf: Optional[str] = Field(default=None, max_length=14)
    rg: Optional[str] = Field(default=None, max_length=20)
    phone: Optional[str] = Field(default=None, max_length=20)
    phone_secondary: Optional[str] = Field(default=None, max_length=20)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = None
    city: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=2)
    zip_code: Optional[str] = Field(default=None, max_length=10)
    authorized_pickup: bool = True
    emergency_contact: bool = False

    model_config = ConfigDict(extra="forbid")


class GuardianCreate(GuardianBase):
    pass


class GuardianUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    relationship: Optional[GuardianRelationship] = Field(default=None)
    cpf: Optional[str] = Field(default=None, max_length=14)
    rg: Optional[str] = Field(default=None, max_length=20)
    phone: Optional[str] = Field(default=None, max_length=20)
    phone_secondary: Optional[str] = Field(default=None, max_length=20)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = None
    city: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=2)
    zip_code: Optional[str] = Field(default=None, max_length=10)
    authorized_pickup: Optional[bool] = None
    emergency_contact: Optional[bool] = None

    model_config = ConfigDict(extra="forbid")


class GuardianResponse(GuardianBase):
    id: UUID
    school_id: UUID
    user_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime
    student_links: list[StudentGuardianResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class GuardianListResponse(BaseModel):
    items: list[GuardianResponse]
    total: int
    page: int
    page_size: int

    model_config = ConfigDict(from_attributes=True)
