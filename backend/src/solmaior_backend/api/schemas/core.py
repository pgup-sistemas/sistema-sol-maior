"""Core entities schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional, List
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, validator


# School Schemas
class SchoolBase(BaseModel):
    """Base school schema."""
    name: str = Field(..., min_length=2, max_length=200, description="School name")
    tenant_code: str = Field(..., min_length=2, max_length=50, description="Unique tenant code")
    slug: Optional[str] = Field(None, max_length=100, description="URL slug")
    address: Optional[str] = Field(None, description="Full address")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=2, description="State code")
    zip_code: Optional[str] = Field(None, max_length=10, description="ZIP code")
    country: str = Field(default="BRA", max_length=3, description="Country code")
    contact_email: EmailStr = Field(..., description="Contact email")
    contact_phone: Optional[str] = Field(None, max_length=20, description="Contact phone")
    timezone: str = Field(default="America/Sao_Paulo", description="Timezone")
    currency: str = Field(default="BRL", max_length=3, description="Currency code")
    locale: str = Field(default="pt_BR", max_length=10, description="Locale code")
    logo_url: Optional[str] = Field(None, max_length=500, description="Logo URL")
    website: Optional[str] = Field(None, max_length=255, description="Website URL")
    plan: str = Field(default="freemium", max_length=20, description="Subscription plan")
    max_students: int = Field(default=50, gt=0, description="Maximum students allowed")
    is_active: bool = Field(default=True, description="School active status")
    trial_ends_at: Optional[datetime] = Field(None, description="Trial period end date")

    model_config = ConfigDict(extra="forbid")


class SchoolCreate(SchoolBase):
    """School creation schema."""
    pass


class SchoolUpdate(BaseModel):
    """School update schema."""
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    slug: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=2)
    zip_code: Optional[str] = Field(None, max_length=10)
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = Field(None, max_length=20)
    logo_url: Optional[str] = Field(None, max_length=500)
    website: Optional[str] = Field(None, max_length=255)
    plan: Optional[str] = Field(None, max_length=20)
    max_students: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None
    trial_ends_at: Optional[datetime] = None

    model_config = ConfigDict(extra="forbid")


class SchoolResponse(SchoolBase):
    """School response schema."""
    id: uuid.UUID = Field(..., description="School ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class SchoolStats(BaseModel):
    """School statistics schema."""
    students: dict = Field(..., description="Student statistics")
    teachers: dict = Field(..., description="Teacher statistics")
    contracts: dict = Field(..., description="Contract statistics")
    payments: dict = Field(..., description="Payment statistics")

    model_config = ConfigDict(from_attributes=True)


# User Schemas
class UserBase(BaseModel):
    """Base user schema."""
    name: str = Field(..., min_length=2, max_length=200, description="Full name")
    email: EmailStr = Field(..., description="Email address")
    role: str = Field(..., description="User role")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    cpf: Optional[str] = Field(None, max_length=14, description="CPF number")
    date_of_birth: Optional[date] = Field(None, description="Date of birth")
    avatar_url: Optional[str] = Field(None, max_length=500, description="Avatar URL")
    is_active: bool = Field(default=True, description="Account active status")
    email_verified: bool = Field(default=False, description="Email verification status")

    @validator('role')
    def validate_role(cls, v):
        allowed_roles = ['admin', 'secretary', 'teacher', 'student', 'guardian']
        if v not in allowed_roles:
            raise ValueError(f'Role must be one of: {allowed_roles}')
        return v

    model_config = ConfigDict(extra="forbid")


class UserCreate(UserBase):
    """User creation schema."""
    password: str = Field(..., min_length=8, description="Password")

    @validator('password')
    def validate_password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserUpdate(BaseModel):
    """User update schema."""
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    email: Optional[EmailStr] = None
    role: Optional[str] = Field(None)
    phone: Optional[str] = Field(None, max_length=20)
    cpf: Optional[str] = Field(None, max_length=14)
    date_of_birth: Optional[date] = None
    avatar_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None
    email_verified: Optional[bool] = None

    @validator('role')
    def validate_role(cls, v):
        if v is not None:
            allowed_roles = ['admin', 'secretary', 'teacher', 'student', 'guardian']
            if v not in allowed_roles:
                raise ValueError(f'Role must be one of: {allowed_roles}')
        return v

    model_config = ConfigDict(extra="forbid")


class UserResponse(UserBase):
    """User response schema."""
    id: uuid.UUID = Field(..., description="User ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    mfa_enabled: bool = Field(..., description="MFA enabled status")
    last_login_at: Optional[datetime] = Field(None, description="Last login timestamp")
    last_login_ip: Optional[str] = Field(None, description="Last login IP")
    failed_login_attempts: int = Field(..., description="Failed login attempts count")
    locked_until: Optional[datetime] = Field(None, description="Account locked until")
    password_changed_at: datetime = Field(..., description="Last password change")
    must_change_password: bool = Field(..., description="Force password change")
    preferences: dict = Field(..., description="User preferences")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class UserListResponse(BaseModel):
    """User list response schema."""
    items: List[UserResponse] = Field(..., description="User list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Guardian Schemas
class GuardianBase(BaseModel):
    """Base guardian schema."""
    name: str = Field(..., min_length=2, max_length=200, description="Full name")
    relationship: str = Field(..., description="Relationship to student")
    cpf: Optional[str] = Field(None, max_length=14, description="CPF number")
    rg: Optional[str] = Field(None, max_length=20, description="RG number")
    phone: Optional[str] = Field(None, max_length=20, description="Primary phone")
    phone_secondary: Optional[str] = Field(None, max_length=20, description="Secondary phone")
    email: Optional[EmailStr] = Field(None, description="Email address")
    address: Optional[str] = Field(None, description="Full address")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=2, description="State code")
    zip_code: Optional[str] = Field(None, max_length=10, description="ZIP code")
    authorized_pickup: bool = Field(default=True, description="Authorized to pickup student")
    emergency_contact: bool = Field(default=False, description="Emergency contact")

    @validator('relationship')
    def validate_relationship(cls, v):
        allowed_relationships = ['mother', 'father', 'guardian', 'other']
        if v not in allowed_relationships:
            raise ValueError(f'Relationship must be one of: {allowed_relationships}')
        return v

    model_config = ConfigDict(extra="forbid")


class GuardianCreate(GuardianBase):
    """Guardian creation schema."""
    user_id: Optional[uuid.UUID] = Field(None, description="Associated user account ID")


class GuardianUpdate(BaseModel):
    """Guardian update schema."""
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    relationship: Optional[str] = Field(None)
    cpf: Optional[str] = Field(None, max_length=14)
    rg: Optional[str] = Field(None, max_length=20)
    phone: Optional[str] = Field(None, max_length=20)
    phone_secondary: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=2)
    zip_code: Optional[str] = Field(None, max_length=10)
    authorized_pickup: Optional[bool] = None
    emergency_contact: Optional[bool] = None

    @validator('relationship')
    def validate_relationship(cls, v):
        if v is not None:
            allowed_relationships = ['mother', 'father', 'guardian', 'other']
            if v not in allowed_relationships:
                raise ValueError(f'Relationship must be one of: {allowed_relationships}')
        return v

    model_config = ConfigDict(extra="forbid")


class GuardianResponse(GuardianBase):
    """Guardian response schema."""
    id: uuid.UUID = Field(..., description="Guardian ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    user_id: Optional[uuid.UUID] = Field(None, description="Associated user account ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class GuardianListResponse(BaseModel):
    """Guardian list response schema."""
    items: List[GuardianResponse] = Field(..., description="Guardian list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Student Schemas
class StudentBase(BaseModel):
    """Base student schema."""
    registration_number: Optional[str] = Field(None, max_length=50, description="Registration number")
    name: str = Field(..., min_length=2, max_length=200, description="Full name")
    date_of_birth: date = Field(..., description="Date of birth")
    email: Optional[EmailStr] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    cpf: Optional[str] = Field(None, max_length=14, description="CPF number")
    rg: Optional[str] = Field(None, max_length=20, description="RG number")
    address: Optional[str] = Field(None, description="Full address")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=2, description="State code")
    zip_code: Optional[str] = Field(None, max_length=10, description="ZIP code")
    status: str = Field(default="active", description="Student status")
    enrollment_date: Optional[date] = Field(None, description="Enrollment date")
    graduation_date: Optional[date] = Field(None, description="Graduation date")
    photo_url: Optional[str] = Field(None, max_length=500, description="Photo URL")
    medical_info: Optional[str] = Field(None, description="Medical information")
    allergies: Optional[str] = Field(None, description="Allergy information")
    emergency_contact_name: Optional[str] = Field(None, max_length=200, description="Emergency contact name")
    emergency_contact_phone: Optional[str] = Field(None, max_length=20, description="Emergency contact phone")
    notes: Optional[str] = Field(None, description="Additional notes")

    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ['active', 'inactive', 'graduated', 'suspended']
        if v not in allowed_statuses:
            raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class StudentCreate(StudentBase):
    """Student creation schema."""
    user_id: Optional[uuid.UUID] = Field(None, description="Associated user account ID")
    guardian_ids: Optional[List[uuid.UUID]] = Field(default=[], description="Guardian IDs to link")


class StudentUpdate(BaseModel):
    """Student update schema."""
    registration_number: Optional[str] = Field(None, max_length=50)
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    date_of_birth: Optional[date] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    cpf: Optional[str] = Field(None, max_length=14)
    rg: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=2)
    zip_code: Optional[str] = Field(None, max_length=10)
    status: Optional[str] = Field(None)
    enrollment_date: Optional[date] = None
    graduation_date: Optional[date] = None
    photo_url: Optional[str] = Field(None, max_length=500)
    medical_info: Optional[str] = None
    allergies: Optional[str] = None
    emergency_contact_name: Optional[str] = Field(None, max_length=200)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = None

    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ['active', 'inactive', 'graduated', 'suspended']
            if v not in allowed_statuses:
                raise ValueError(f'Status must be one of: {allowed_statuses}')
        return v

    model_config = ConfigDict(extra="forbid")


class StudentResponse(StudentBase):
    """Student response schema."""
    id: uuid.UUID = Field(..., description="Student ID")
    school_id: uuid.UUID = Field(..., description="School ID")
    user_id: Optional[uuid.UUID] = Field(None, description="Associated user account ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class StudentWithGuardians(StudentResponse):
    """Student response with guardians included."""
    guardians: List[GuardianResponse] = Field(default=[], description="Student guardians")

    model_config = ConfigDict(from_attributes=True)


class StudentListResponse(BaseModel):
    """Student list response schema."""
    items: List[StudentResponse] = Field(..., description="Student list")
    total: int = Field(..., description="Total count")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Page size")

    model_config = ConfigDict(from_attributes=True)


# Student-Guardian Link Schemas
class StudentGuardianLink(BaseModel):
    """Student-guardian link schema."""
    student_id: uuid.UUID = Field(..., description="Student ID")
    guardian_id: uuid.UUID = Field(..., description="Guardian ID")
    is_primary: bool = Field(default=False, description="Primary guardian")
    is_financial_responsible: bool = Field(default=False, description="Financially responsible")
    can_authorize_medical: bool = Field(default=False, description="Can authorize medical treatment")

    model_config = ConfigDict(extra="forbid")


class StudentGuardianResponse(BaseModel):
    """Student-guardian link response schema."""
    id: uuid.UUID = Field(..., description="Link ID")
    student_id: uuid.UUID = Field(..., description="Student ID")
    guardian_id: uuid.UUID = Field(..., description="Guardian ID")
    is_primary: bool = Field(..., description="Primary guardian")
    is_financial_responsible: bool = Field(..., description="Financially responsible")
    can_authorize_medical: bool = Field(..., description="Can authorize medical treatment")
    created_at: datetime = Field(..., description="Creation timestamp")

    model_config = ConfigDict(from_attributes=True)


# Search Schemas
class StudentSearchRequest(BaseModel):
    """Student search request schema."""
    query: str = Field(..., min_length=2, description="Search query")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")


class UserSearchRequest(BaseModel):
    """User search request schema."""
    query: str = Field(..., min_length=2, description="Search query")
    role: Optional[str] = Field(None, description="Filter by role")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Page size")

    model_config = ConfigDict(extra="forbid")
