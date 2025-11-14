"""Student-related Pydantic schemas for API validation."""

from __future__ import annotations

from datetime import date
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, validator


class StudentBase(BaseModel):
    """Base student schema with common fields."""
    name: str = Field(..., min_length=2, max_length=200, description="Student full name")
    email: Optional[EmailStr] = Field(None, description="Student email")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    date_of_birth: date = Field(..., description="Date of birth")
    address: Optional[str] = Field(None, description="Address")
    city: Optional[str] = Field(None, max_length=100, description="City")
    state: Optional[str] = Field(None, max_length=2, description="State abbreviation")
    zip_code: Optional[str] = Field(None, max_length=10, description="ZIP code")
    cpf: Optional[str] = Field(None, max_length=14, description="CPF number")
    rg: Optional[str] = Field(None, max_length=20, description="RG number")
    medical_info: Optional[str] = Field(None, description="Medical information")
    allergies: Optional[str] = Field(None, description="Allergies")
    emergency_contact_name: Optional[str] = Field(None, max_length=200, description="Emergency contact name")
    emergency_contact_phone: Optional[str] = Field(None, max_length=20, description="Emergency contact phone")
    notes: Optional[str] = Field(None, description="Additional notes")

    @validator('state')
    def validate_state(cls, v):
        """Validate state abbreviation for Brazil."""
        if v and len(v) != 2:
            raise ValueError('State must be 2 characters')
        valid_states = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 
                       'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 
                       'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']
        if v and v.upper() not in valid_states:
            raise ValueError('Invalid Brazilian state')
        return v.upper() if v else v

    @validator('cpf')
    def validate_cpf(cls, v):
        """Basic CPF validation."""
        if v:
            cpf_digits = ''.join(filter(str.isdigit, v))
            if len(cpf_digits) != 11:
                raise ValueError('CPF must have 11 digits')
        return v

    @validator('zip_code')
    def format_zip_code(cls, v):
        """Format ZIP code."""
        if v:
            digits = ''.join(filter(str.isdigit, v))
            if len(digits) == 8:
                return f"{digits[:5]}-{digits[5:]}"
        return v


class StudentCreate(StudentBase):
    """Schema for creating a new student."""
    pass


class StudentUpdate(BaseModel):
    """Schema for updating student data."""
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    date_of_birth: Optional[date] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=2)
    zip_code: Optional[str] = Field(None, max_length=10)
    cpf: Optional[str] = Field(None, max_length=14)
    rg: Optional[str] = Field(None, max_length=20)
    status: Optional[str] = Field(None, description="Student status")
    medical_info: Optional[str] = None
    allergies: Optional[str] = None
    emergency_contact_name: Optional[str] = Field(None, max_length=200)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    notes: Optional[str] = None

    @validator('status')
    def validate_status(cls, v):
        """Validate student status."""
        if v:
            valid_statuses = ['active', 'inactive', 'graduated', 'suspended']
            if v not in valid_statuses:
                raise ValueError(f'Status must be one of: {valid_statuses}')
        return v

    @validator('state')
    def validate_state(cls, v):
        """Validate state abbreviation for Brazil."""
        if v and len(v) != 2:
            raise ValueError('State must be 2 characters')
        valid_states = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 
                       'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 
                       'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']
        if v and v.upper() not in valid_states:
            raise ValueError('Invalid Brazilian state')
        return v.upper() if v else v


class StudentResponse(StudentBase):
    """Schema for student response data."""
    id: UUID
    school_id: UUID
    registration_number: Optional[str] = None
    status: str
    enrollment_date: Optional[date] = None
    graduation_date: Optional[date] = None
    created_at: date
    updated_at: date

    class Config:
        from_attributes = True


class StudentWithDetails(StudentResponse):
    """Schema for student with related data."""
    guardians: List['GuardianResponse'] = []
    contracts: List['ContractResponse'] = []
    lessons: List['LessonResponse'] = []
    attendance: List['AttendanceResponse'] = []
    payments: List['PaymentResponse'] = []


class StudentListResponse(BaseModel):
    """Schema for paginated student list."""
    students: List[StudentResponse]
    total: int
    page: int
    per_page: int
    pages: int
    has_prev: bool
    has_next: bool


class StudentSearchResponse(BaseModel):
    """Schema for student search results."""
    id: UUID
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    status: str
    registration_number: Optional[str] = None


class GuardianBase(BaseModel):
    """Base guardian schema."""
    name: str = Field(..., min_length=2, max_length=200)
    relationship: str = Field(..., description="Relationship to student")
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=2)
    zip_code: Optional[str] = Field(None, max_length=10)

    @validator('relationship')
    def validate_relationship(cls, v):
        """Validate guardian relationship."""
        valid_relationships = ['mother', 'father', 'guardian', 'other']
        if v not in valid_relationships:
            raise ValueError(f'Relationship must be one of: {valid_relationships}')
        return v


class GuardianCreate(GuardianBase):
    """Schema for creating a guardian."""
    pass


class GuardianResponse(GuardianBase):
    """Schema for guardian response."""
    id: UUID
    is_primary: bool = False
    is_financial_responsible: bool = False
    created_at: date

    class Config:
        from_attributes = True


class StudentStatistics(BaseModel):
    """Schema for student statistics."""
    total_students: int
    active_students: int
    inactive_students: int
    graduated_students: int
    suspended_students: int
    recent_registrations: int
    students_with_overdue_payments: int
    status_distribution: dict


# Import forward references
from .lessons import LessonResponse
from .payments import PaymentResponse
from .contracts import ContractResponse
