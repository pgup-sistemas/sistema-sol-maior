"""Schemas for student-guardian associations."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class StudentGuardianBase(BaseModel):
    is_primary: bool = False
    is_financial_responsible: bool = False
    can_authorize_medical: bool = False

    model_config = ConfigDict(extra="forbid")


class StudentGuardianCreate(StudentGuardianBase):
    student_id: UUID
    guardian_id: UUID


class StudentGuardianUpdate(BaseModel):
    is_primary: Optional[bool] = None
    is_financial_responsible: Optional[bool] = None
    can_authorize_medical: Optional[bool] = None

    model_config = ConfigDict(extra="forbid")


class StudentGuardianResponse(StudentGuardianBase):
    id: UUID
    student_id: UUID
    guardian_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
