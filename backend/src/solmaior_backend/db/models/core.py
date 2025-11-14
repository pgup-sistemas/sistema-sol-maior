"""Core database models aligned with the SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, UTC
from decimal import Decimal
from typing import List, Optional
import os

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    BigInteger,
)
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship as sa_relationship

from flask_login import UserMixin

from solmaior_backend.db.base import Base

_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
_DB_SCHEME = _DATABASE_URL.split(":", 1)[0]
_IS_SQLITE = _DB_SCHEME.startswith("sqlite")


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _json_column(**kwargs):
    column_kwargs = dict(kwargs)
    column_kwargs.pop("server_default", None)
    json_type = JSONB().with_variant(JSON(), "sqlite")
    return mapped_column(json_type, **column_kwargs)


def _timestamp_column(*, include_onupdate: bool = False, **kwargs):
    column_kwargs = {"default": _utcnow, "server_default": "now()"}
    column_kwargs.update(kwargs)
    if include_onupdate:
        column_kwargs["onupdate"] = _utcnow
    return mapped_column(DateTime(timezone=True), **column_kwargs)


_LESSON_SLOT_CONSTRAINT_KWARGS = {} if _IS_SQLITE else {}


class School(Base):
    """Tenant entity representing a music school."""

    __tablename__ = "schools"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("tenant_code", name="uq_schools_tenant_code"),
                CheckConstraint("max_students > 0", name="ck_schools_max_students_positive"),
                Index("ix_schools_tenant_code_active", "tenant_code", "is_active") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=not _IS_SQLITE)
    tenant_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=not _IS_SQLITE)
    slug: Mapped[str | None] = mapped_column(String(100), unique=True)
    address: Mapped[str | None] = mapped_column(Text())
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(2))
    zip_code: Mapped[str | None] = mapped_column(String(10))
    country: Mapped[str] = mapped_column(String(3), default="BRA", server_default="BRA")
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_phone: Mapped[str | None] = mapped_column(String(20))
    timezone: Mapped[str] = mapped_column(String(50), default="America/Sao_Paulo", server_default="America/Sao_Paulo")
    currency: Mapped[str] = mapped_column(String(3), default="BRL", server_default="BRL")
    locale: Mapped[str] = mapped_column(String(10), default="pt_BR", server_default="pt_BR")
    logo_url: Mapped[str | None] = mapped_column(String(500))
    website: Mapped[str | None] = mapped_column(String(255))
    plan: Mapped[str] = mapped_column(String(20), default="freemium", server_default="freemium")
    max_students: Mapped[int] = mapped_column(Integer, default=50, server_default="50")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)

    uploads: Mapped[list["FileUpload"]] = sa_relationship(
        "FileUpload",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    calendar_events: Mapped[list["AcademicCalendar"]] = sa_relationship(
        "AcademicCalendar",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    contracts: Mapped[list["Contract"]] = sa_relationship(
        "Contract",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    payments: Mapped[list["Payment"]] = sa_relationship(
        "Payment",
        back_populates="school",
        cascade="all, delete-orphan",
    )
    users: Mapped[list["User"]] = sa_relationship(
        "User",
        back_populates="school",
        cascade="all, delete-orphan",
    )


USER_ROLE_ENUM = Enum(
    "admin",
    "secretary",
    "teacher",
    "student",
    "guardian",
    name="user_role_enum",
)


class User(UserMixin, Base):
    """System users scoped by school."""

    __tablename__ = "users"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("email", name="uq_users_email"),
                CheckConstraint("failed_login_attempts >= 0", name="ck_users_failed_attempts_positive"),
                Index("ix_users_school_id_email", "school_id", "email") if not _IS_SQLITE else None,
                Index("ix_users_school_id_role", "school_id", "role") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=not _IS_SQLITE)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(USER_ROLE_ENUM, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    cpf: Mapped[str | None] = mapped_column(String(14))
    date_of_birth: Mapped[Date | None] = mapped_column(Date())
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    mfa_secret: Mapped[str | None] = mapped_column(String(255))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_ip: Mapped[str | None] = mapped_column(String(45))
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default="now()")
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    preferences: Mapped[dict] = _json_column(default=dict, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default="now()")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default="now()")

    uploads: Mapped[list["FileUpload"]] = sa_relationship(
        "FileUpload",
        back_populates="uploader",
        cascade="all, delete-orphan",
    )
    signed_contracts: Mapped[list["Contract"]] = sa_relationship(
        "Contract",
        back_populates="signed_by",
        cascade="all, delete-orphan",
    )
    processed_payments: Mapped[list["Payment"]] = sa_relationship(
        "Payment",
        back_populates="processed_by",
        cascade="all, delete-orphan",
    )
    created_calendar_events: Mapped[list["AcademicCalendar"]] = sa_relationship(
        "AcademicCalendar",
        back_populates="creator",
        cascade="all, delete-orphan",
    )
    school: Mapped["School"] = sa_relationship("School", back_populates="users")


ROLE_SCOPE_ENUM = Enum(
    "school_level",
    "teacher_level",
    "student_level",
    "guardian_level",
    name="role_scope_enum",
)


class Role(Base):
    """RBAC role metadata with permissions."""

    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("name", name="uq_roles_name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    scope: Mapped[str] = mapped_column(ROLE_SCOPE_ENUM, nullable=False)
    permissions: Mapped[list[str]] = _json_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default="now()")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default="now()")


GUARDIAN_RELATIONSHIP_ENUM = Enum(
    "mother",
    "father",
    "guardian",
    "other",
    name="guardian_relationship_enum",
)


class Guardian(Base):
    """Guardian entity linking to schools and optional user account."""

    __tablename__ = "guardians"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("user_id", name="uq_guardians_user_id"),
                UniqueConstraint("school_id", "cpf", name="uq_guardians_school_cpf"),
                Index("ix_guardians_school_id", "school_id") if not _IS_SQLITE else None,
                Index("ix_guardians_cpf", "cpf") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    relationship: Mapped[str] = mapped_column(GUARDIAN_RELATIONSHIP_ENUM, nullable=False)
    cpf: Mapped[str | None] = mapped_column(String(14))
    rg: Mapped[str | None] = mapped_column(String(20))
    phone: Mapped[str | None] = mapped_column(String(20))
    phone_secondary: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text())
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(2))
    zip_code: Mapped[str | None] = mapped_column(String(10))
    authorized_pickup: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    emergency_contact: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default="now()")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default="now()")
    student_links: Mapped[list["StudentGuardian"]] = sa_relationship(
        "StudentGuardian",
        back_populates="guardian",
        cascade="all, delete-orphan",
    )
    contracts: Mapped[list["Contract"]] = sa_relationship(
        "Contract",
        back_populates="guardian",
        cascade="all, delete-orphan",
    )


STUDENT_STATUS_ENUM = Enum(
    "active",
    "inactive",
    "graduated",
    "suspended",
    name="student_status_enum",
)


class Student(Base):
    """Student entity with academic and emergency details."""

    __tablename__ = "students"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("user_id", name="uq_students_user_id"),
                UniqueConstraint("school_id", "registration_number", name="uq_students_school_registration"),
                UniqueConstraint("school_id", "cpf", name="uq_students_school_cpf"),
                UniqueConstraint("school_id", "email", name="uq_students_school_email"),
                Index("ix_students_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_students_registration_number", "registration_number") if not _IS_SQLITE else None,
                Index("ix_students_email", "email") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), unique=True)
    registration_number: Mapped[str | None] = mapped_column(String(50))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date())
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(20))
    cpf: Mapped[str | None] = mapped_column(String(14), unique=True)
    rg: Mapped[str | None] = mapped_column(String(20))
    address: Mapped[str | None] = mapped_column(Text())
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(2))
    zip_code: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(STUDENT_STATUS_ENUM, default="active", server_default="active")
    enrollment_date: Mapped[date | None] = mapped_column(Date(), server_default=text("CURRENT_DATE"))
    graduation_date: Mapped[date | None] = mapped_column(Date())
    photo_url: Mapped[str | None] = mapped_column(String(500))
    medical_info: Mapped[str | None] = mapped_column(Text())
    allergies: Mapped[str | None] = mapped_column(Text())
    emergency_contact_name: Mapped[str | None] = mapped_column(String(200))
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)
    guardian_links: Mapped[list["StudentGuardian"]] = sa_relationship(
        "StudentGuardian",
        back_populates="student",
        cascade="all, delete-orphan",
    )
    lesson_links: Mapped[list["LessonStudent"]] = sa_relationship(
        "LessonStudent",
        back_populates="student",
        cascade="all, delete-orphan",
    )
    attendance_records: Mapped[list["Attendance"]] = sa_relationship(
        "Attendance",
        back_populates="student",
        cascade="all, delete-orphan",
    )
    contracts: Mapped[list["Contract"]] = sa_relationship(
        "Contract",
        back_populates="student",
        cascade="all, delete-orphan",
    )
    payments: Mapped[list["Payment"]] = sa_relationship(
        "Payment",
        back_populates="student",
        cascade="all, delete-orphan",
    )


class StudentGuardian(Base):
    """Associative table between students and guardians."""

    __tablename__ = "student_guardians"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("student_id", "guardian_id", name="uq_student_guardian_pair"),
                Index("ix_student_guardians_student_id", "student_id") if not _IS_SQLITE else None,
                Index("ix_student_guardians_guardian_id", "guardian_id") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    guardian_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("guardians.id", ondelete="CASCADE"), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_financial_responsible: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    can_authorize_medical: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = _timestamp_column()
    student: Mapped["Student"] = sa_relationship("Student", back_populates="guardian_links")
    guardian: Mapped["Guardian"] = sa_relationship("Guardian", back_populates="student_links")


COURSE_LEVEL_ENUM = Enum(
    "beginner",
    "intermediate",
    "advanced",
    name="course_level_enum",
)


LESSON_STATUS_ENUM = Enum(
    "scheduled",
    "confirmed",
    "completed",
    "cancelled",
    "rescheduled",
    name="lesson_status_enum",
)


TEACHER_CONTRACT_TYPE_ENUM = Enum(
    "clt",
    "pj",
    "freelance",
    name="teacher_contract_type_enum",
)


LESSON_STUDENT_STATUS_ENUM = Enum(
    "enrolled",
    "waitlist",
    "dropped",
    name="lesson_student_status_enum",
)


CONTRACT_STATUS_ENUM = Enum(
    "draft",
    "pending_signature",
    "signed",
    "active",
    "expired",
    "cancelled",
    name="contract_status_enum",
)


PAYMENT_STATUS_ENUM = Enum(
    "pending",
    "processing",
    "paid",
    "overdue",
    "cancelled",
    "refunded",
    "failed",
    name="payment_status_enum",
)


PAYMENT_METHOD_ENUM = Enum(
    "credit_card",
    "boleto",
    "pix",
    "cash",
    "bank_transfer",
    "check",
    name="payment_method_enum",
)


PAYMENT_GATEWAY_ENUM = Enum(
    "stripe",
    "asaas",
    "mercadopago",
    "manual",
    name="payment_gateway_enum",
)


class Course(Base):
    """Course offerings available within a school scope."""

    __tablename__ = "courses"
    __table_args__ = (
        Index("ix_courses_school_id_active", "school_id", "is_active") if not _IS_SQLITE else None,
        Index("ix_courses_instrument", "instrument") if not _IS_SQLITE else None,
        CheckConstraint("duration_weeks > 0", name="ck_courses_duration_weeks_positive"),
        CheckConstraint("lessons_per_week > 0", name="ck_courses_lessons_per_week_positive"),
        CheckConstraint("lesson_duration IN (30,45,60)", name="ck_courses_lesson_duration_enum"),
        CheckConstraint("max_group_size > 0", name="ck_courses_max_group_size_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(100))
    instrument: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[str] = mapped_column(COURSE_LEVEL_ENUM, nullable=False)
    duration_weeks: Mapped[int] = mapped_column(Integer, nullable=False, default=52, server_default="52")
    lessons_per_week: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    lesson_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=60, server_default="60")
    group_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    max_group_size: Mapped[int] = mapped_column(Integer, nullable=False, default=4, server_default="4")
    min_age: Mapped[int | None] = mapped_column(Integer)
    max_age: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text())
    requirements: Mapped[str | None] = mapped_column(Text())
    monthly_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00")
    enrollment_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00")
    material_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    lessons: Mapped[list["Lesson"]] = sa_relationship("Lesson", back_populates="course")
    contracts: Mapped[list["Contract"]] = sa_relationship("Contract", back_populates="course")
    students: Mapped[list["Student"]] = sa_relationship(
        "Student",
        secondary=lambda: Lesson.__table__.join(
            LessonStudent.__table__,
            Lesson.__table__.c.id == LessonStudent.__table__.c.lesson_id,
        ),
        primaryjoin=lambda: Course.id == Lesson.__table__.c.course_id,
        secondaryjoin=lambda: Student.id == LessonStudent.__table__.c.student_id,
        viewonly=True,
    )
    payments: Mapped[list["Payment"]] = sa_relationship("Payment", back_populates="course")


class Contract(Base):
    """Enrollment contracts linking students, courses and guardians."""

    __tablename__ = "contracts"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("contract_number", name="uq_contracts_contract_number"),
                CheckConstraint("end_date > start_date", name="ck_contracts_date_range"),
                CheckConstraint("monthly_amount >= 0", name="ck_contracts_monthly_amount_positive"),
                CheckConstraint("payment_day >= 1 AND payment_day <= 28", name="ck_contracts_payment_day_range"),
                Index("ix_contracts_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_contracts_student_id", "student_id") if not _IS_SQLITE else None,
                Index("ix_contracts_contract_number", "contract_number") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=not _IS_SQLITE
    )
    guardian_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guardians.id", ondelete="SET NULL"), index=not _IS_SQLITE
    )
    contract_number: Mapped[str | None] = mapped_column(String(50), unique=True)
    start_date: Mapped[date] = mapped_column(Date(), nullable=False)
    end_date: Mapped[date] = mapped_column(Date(), nullable=False)
    monthly_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    enrollment_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    material_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    discount_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    discount_reason: Mapped[str | None] = mapped_column(Text())
    payment_day: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default="5")
    pdf_document_url: Mapped[str | None] = mapped_column(String(500))
    signed_pdf_url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        CONTRACT_STATUS_ENUM, nullable=False, default="draft", server_default="draft"
    )
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    signed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    ip_address: Mapped[str | None] = mapped_column(String(45))
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    school: Mapped["School"] = sa_relationship("School", back_populates="contracts")
    student: Mapped["Student"] = sa_relationship("Student", back_populates="contracts")
    course: Mapped["Course"] = sa_relationship("Course", back_populates="contracts")
    guardian: Mapped["Guardian"] = sa_relationship("Guardian", back_populates="contracts")
    signed_by: Mapped[Optional["User"]] = sa_relationship("User", back_populates="signed_contracts")
    payments: Mapped[list["Payment"]] = sa_relationship("Payment", back_populates="contract")


class Payment(Base):
    """Payments generated for subscriptions or manual billing."""

    __tablename__ = "payments"
    __table_args__ = tuple(
        filter(
            None,
            [
                CheckConstraint("amount >= 0", name="ck_payments_amount_positive"),
                CheckConstraint("discount_amount >= 0", name="ck_payments_discount_positive"),
                CheckConstraint("interest_amount >= 0", name="ck_payments_interest_positive"),
                CheckConstraint("penalty_amount >= 0", name="ck_payments_penalty_positive"),
                CheckConstraint("total_paid >= 0", name="ck_payments_total_paid_positive"),
                CheckConstraint("total_installments > 0", name="ck_payments_total_installments_positive"),
                CheckConstraint("installment_number > 0", name="ck_payments_installment_number_positive"),
                Index("ix_payments_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_payments_student_due", "student_id", "due_date") if not _IS_SQLITE else None,
                Index("ix_payments_gateway_tx", "gateway_transaction_id") if not _IS_SQLITE else None,
                Index("ix_payments_status_due", "status", "due_date") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    subscription_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=not _IS_SQLITE)
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    contract_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="SET NULL"), index=not _IS_SQLITE
    )
    course_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="SET NULL"), index=not _IS_SQLITE
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    due_date: Mapped[date] = mapped_column(Date(), nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payment_method: Mapped[str] = mapped_column(
        PAYMENT_METHOD_ENUM, nullable=False, default="boleto", server_default="boleto"
    )
    status: Mapped[str] = mapped_column(
        PAYMENT_STATUS_ENUM, nullable=False, default="pending", server_default="pending"
    )
    gateway: Mapped[str | None] = mapped_column(PAYMENT_GATEWAY_ENUM)
    gateway_transaction_id: Mapped[str | None] = mapped_column(String(255))
    gateway_payment_url: Mapped[str | None] = mapped_column(String(500))
    boleto_code: Mapped[str | None] = mapped_column(String(100))
    pix_qrcode: Mapped[str | None] = mapped_column(Text())
    pix_code: Mapped[str | None] = mapped_column(Text())
    installment_number: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    total_installments: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    interest_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    penalty_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    total_paid: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00"
    )
    description: Mapped[str | None] = mapped_column(Text())
    notes: Mapped[str | None] = mapped_column(Text())
    processed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    school: Mapped["School"] = sa_relationship("School", back_populates="payments")
    student: Mapped["Student"] = sa_relationship("Student", back_populates="payments")
    contract: Mapped[Optional["Contract"]] = sa_relationship("Contract", back_populates="payments")
    course: Mapped[Optional["Course"]] = sa_relationship("Course", back_populates="payments")
    processed_by: Mapped[Optional["User"]] = sa_relationship("User", back_populates="processed_payments")

class Teacher(Base):
    """Teacher profiles associated with a school."""

    __tablename__ = "teachers"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("user_id", name="uq_teachers_user_id"),
                UniqueConstraint("cpf", name="uq_teachers_cpf"),
                Index("ix_teachers_school_id_active", "school_id", "is_active") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    specialization: Mapped[str | None] = mapped_column(String(255))
    bio: Mapped[str | None] = mapped_column(Text())
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(20))
    cpf: Mapped[str | None] = mapped_column(String(14))
    rg: Mapped[str | None] = mapped_column(String(20))
    hire_date: Mapped[date | None] = mapped_column(Date(), default=date.today, server_default=text("CURRENT_DATE"))
    contract_type: Mapped[str] = mapped_column(
        TEACHER_CONTRACT_TYPE_ENUM,
        nullable=False,
        default="freelance",
        server_default="freelance",
    )
    hourly_rate: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"), server_default="0.00")
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"), server_default="0.00")
    bank_account: Mapped[str | None] = mapped_column(String(50))
    pix_key: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    photo_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    availabilities: Mapped[list["TeacherAvailability"]] = sa_relationship(
        "TeacherAvailability", back_populates="teacher", cascade="all, delete-orphan"
    )
    lessons: Mapped[list["Lesson"]] = sa_relationship("Lesson", back_populates="teacher")


class Room(Base):
    """Physical rooms available for lessons."""

    __tablename__ = "rooms"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("school_id", "code", name="uq_rooms_school_code"),
                CheckConstraint("capacity > 0", name="ck_rooms_capacity_positive"),
                Index("ix_rooms_school_id_available", "school_id", "is_available") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str | None] = mapped_column(String(20))
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    floor: Mapped[int | None] = mapped_column(Integer)
    equipment: Mapped[list[str]] = _json_column(nullable=False, default=list, server_default=text("'[]'::jsonb"))
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    lessons: Mapped[list["Lesson"]] = sa_relationship("Lesson", back_populates="room")


class TeacherAvailability(Base):
    """Recurring or ad-hoc teacher availability slots."""

    __tablename__ = "teacher_availabilities"
    __table_args__ = tuple(
        filter(
            None,
            [
                CheckConstraint("end_time > start_time", name="ck_teacher_availabilities_time_window"),
                CheckConstraint("day_of_week >= 0 AND day_of_week <= 6", name="ck_teacher_availabilities_day_of_week_range"),
                CheckConstraint("default_duration IN (30,45,60)", name="ck_teacher_availabilities_default_duration_enum"),
                Index("ix_teacher_availabilities_teacher_day", "teacher_id", "day_of_week") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time(), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(), nullable=False)
    default_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=60, server_default="60")
    room_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="SET NULL"))
    is_recurring: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    valid_from: Mapped[date | None] = mapped_column(Date(), default=date.today, server_default=text("CURRENT_DATE"))
    valid_until: Mapped[date | None] = mapped_column(Date())
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    teacher: Mapped["Teacher"] = sa_relationship("Teacher", back_populates="availabilities")
    room: Mapped[Optional["Room"]] = sa_relationship("Room")


class Lesson(Base):
    """Scheduled lessons assigned to teachers, rooms and courses."""

    __tablename__ = "lessons"
    __table_args__ = tuple(
        filter(
            None,
            [
                CheckConstraint("end_time > start_time", name="ck_lessons_time_window"),
                CheckConstraint("max_students > 0", name="ck_lessons_max_students_positive"),
                CheckConstraint("duration IN (30,45,60)", name="ck_lessons_duration_enum"),
                Index("ix_lessons_school_id_date_status", "school_id", "date", "status") if not _IS_SQLITE else None,
                Index("ix_lessons_teacher_id_date", "teacher_id", "date") if not _IS_SQLITE else None,
                Index("ix_lessons_room_id_date", "room_id", "date") if not _IS_SQLITE else None,
                UniqueConstraint(
                    "room_id",
                    "date",
                    "start_time",
                    name="uq_lessons_active_slot",
                    **_LESSON_SLOT_CONSTRAINT_KWARGS,
                ),
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    teacher_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False, index=not _IS_SQLITE
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=not _IS_SQLITE
    )
    is_group: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    max_students: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    date: Mapped[date] = mapped_column(Date(), nullable=False)
    start_time: Mapped[time] = mapped_column(Time(), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(), nullable=False)
    duration: Mapped[int] = mapped_column(Integer, nullable=False, default=60, server_default="60")
    status: Mapped[str] = mapped_column(LESSON_STATUS_ENUM, nullable=False, default="scheduled", server_default="scheduled")
    cancellation_reason: Mapped[str | None] = mapped_column(Text())
    cancelled_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rescheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_changed_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    makeup_lesson: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    original_lesson_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="SET NULL"))
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    course: Mapped["Course"] = sa_relationship("Course", back_populates="lessons")
    teacher: Mapped["Teacher"] = sa_relationship("Teacher", back_populates="lessons")
    room: Mapped["Room"] = sa_relationship("Room", back_populates="lessons")
    original_lesson: Mapped[Optional["Lesson"]] = sa_relationship("Lesson", remote_side="Lesson.id")
    student_links: Mapped[list["LessonStudent"]] = sa_relationship(
        "LessonStudent",
        back_populates="lesson",
        cascade="all, delete-orphan",
    )
    attendance_records: Mapped[list["Attendance"]] = sa_relationship(
        "Attendance",
        back_populates="lesson",
        cascade="all, delete-orphan",
    )
    media_items: Mapped[list["LessonMedia"]] = sa_relationship(
        "LessonMedia",
        back_populates="lesson",
        cascade="all, delete-orphan",
    )


class LessonStudent(Base):
    """Enrollment relationship between lessons and students."""

    __tablename__ = "lesson_students"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("lesson_id", "student_id", name="uq_lesson_student_unique"),
                Index("ix_lesson_students_lesson_id", "lesson_id") if not _IS_SQLITE else None,
                Index("ix_lesson_students_student_id", "student_id") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    enrollment_status: Mapped[str] = mapped_column(
        LESSON_STUDENT_STATUS_ENUM, nullable=False, default="enrolled", server_default="enrolled"
    )
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    dropped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )

    lesson: Mapped["Lesson"] = sa_relationship("Lesson", back_populates="student_links")
    student: Mapped["Student"] = sa_relationship("Student", back_populates="lesson_links")


ATTENDANCE_STATUS_ENUM = Enum(
    "present",
    "absent",
    "justified",
    "late",
    name="attendance_status_enum",
)


MEDIA_TYPE_ENUM = Enum(
    "video",
    "audio",
    "document",
    "image",
    name="lesson_media_type_enum",
)


FILE_UPLOAD_STATUS_ENUM = Enum(
    "pending",
    "clean",
    "infected",
    "failed",
    name="file_upload_status_enum",
)


ACADEMIC_CALENDAR_TYPE_ENUM = Enum(
    "holiday",
    "break",
    "recital_period",
    "enrollment_period",
    "exam_period",
    "event",
    name="academic_calendar_type_enum",
)


ACADEMIC_CALENDAR_RECURRENCE_ENUM = Enum(
    "yearly",
    "monthly",
    "weekly",
    name="academic_calendar_recurrence_enum",
)


class Attendance(Base):
    """Attendance records for lessons."""

    __tablename__ = "attendance"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("lesson_id", "student_id", name="uq_attendance_lesson_student"),
                Index("ix_attendance_lesson_id", "lesson_id") if not _IS_SQLITE else None,
                Index("ix_attendance_student_id", "student_id") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(ATTENDANCE_STATUS_ENUM, nullable=False, default="present", server_default="present")
    arrival_time: Mapped[time | None] = mapped_column(Time())
    justification: Mapped[str | None] = mapped_column(Text())
    marked_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    marked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    lesson: Mapped["Lesson"] = sa_relationship("Lesson", back_populates="attendance_records")
    student: Mapped["Student"] = sa_relationship("Student", back_populates="attendance_records")


class LessonMedia(Base):
    """Media assets associated with a lesson."""

    __tablename__ = "lesson_media"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_lesson_media_lesson_id", "lesson_id") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    media_type: Mapped[str] = mapped_column(MEDIA_TYPE_ENUM, nullable=False)
    file_url: Mapped[str | None] = mapped_column(String(500))
    external_url: Mapped[str | None] = mapped_column(String(500))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    visible_to_students: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    download_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    views_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    lesson: Mapped["Lesson"] = sa_relationship("Lesson", back_populates="media_items")


# FileUpload model moved to extended.py to avoid duplication


class AcademicCalendar(Base):
    """Academic calendar entries for holidays and blocked periods."""

    __tablename__ = "academic_calendar"
    __table_args__ = (
        Index("ix_academic_calendar_school_dates", "school_id", "start_date", "end_date") if not _IS_SQLITE else None,
        CheckConstraint("end_date >= start_date", name="ck_academic_calendar_date_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    start_date: Mapped[date] = mapped_column(Date(), nullable=False)
    end_date: Mapped[date] = mapped_column(Date(), nullable=False)
    type: Mapped[str] = mapped_column(ACADEMIC_CALENDAR_TYPE_ENUM, nullable=False)
    blocks_scheduling: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    is_recurring: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    recurrence_pattern: Mapped[str | None] = mapped_column(ACADEMIC_CALENDAR_RECURRENCE_ENUM)
    color_hex: Mapped[str] = mapped_column(String(7), nullable=False, default="#3B82F6", server_default="#3B82F6")
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, server_default="now()"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, server_default="now()"
    )

    school: Mapped["School"] = sa_relationship("School", back_populates="calendar_events")
    creator: Mapped["User"] = sa_relationship("User", back_populates="created_calendar_events")


class RefreshToken(Base):
    """JWT refresh tokens for secure session management."""

    __tablename__ = "refresh_tokens"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("token_hash", name="uq_refresh_tokens_hash"),
                Index("ix_refresh_tokens_user_id_revoked", "user_id", "is_revoked") if not _IS_SQLITE else None,
                Index("ix_refresh_tokens_expires_at", "expires_at") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=not _IS_SQLITE)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=not _IS_SQLITE)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    device_info: Mapped[str | None] = mapped_column(String(500))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default="now()")


class PasswordHistory(Base):
    """Password history to prevent reuse and enforce policy."""

    __tablename__ = "password_history"
    __table_args__ = (
        Index("ix_password_history_user_id_created", "user_id", "created_at") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default="now()")


# ===== FASE 1: MODELOS FINANCEIROS E RENOVAÇÕES =====


class PaymentPlan(Base):
    """Payment plan for subscriptions."""

    __tablename__ = "payment_plans"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_payment_plans_amount_positive"),
        Index("ix_payment_plans_school_id_active", "school_id", "is_active") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    billing_cycle: Mapped[str] = mapped_column(
        Enum("monthly", "quarterly", "semiannual", "annual", name="billing_cycle"),
        nullable=False,
        default="monthly",
        server_default="monthly"
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    setup_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Subscription(Base):
    """Student subscription for recurring billing."""

    __tablename__ = "subscriptions"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_subscriptions_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_subscriptions_student_id", "student_id") if not _IS_SQLITE else None,
                Index("ix_subscriptions_next_billing_date", "next_billing_date") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    contract_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payment_plans.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum("active", "suspended", "cancelled", "pending", name="subscription_status"),
        nullable=False,
        default="pending",
        server_default="pending"
    )
    billing_cycle: Mapped[str] = mapped_column(
        Enum("monthly", "quarterly", "semiannual", "annual", name="subscription_billing_cycle"),
        nullable=False,
        default="monthly",
        server_default="monthly"
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    next_billing_date: Mapped[date] = mapped_column(Date, nullable=False, index=not _IS_SQLITE)
    last_billing_date: Mapped[date | None] = mapped_column(Date)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancellation_reason: Mapped[str | None] = mapped_column(Text())
    trial_end_date: Mapped[date | None] = mapped_column(Date)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Invoice(Base):
    """Invoice for billing."""

    __tablename__ = "invoices"
    __table_args__ = tuple(
        filter(
            None,
            [
                UniqueConstraint("invoice_number", name="uq_invoices_invoice_number"),
                Index("ix_invoices_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_invoices_invoice_number", "invoice_number") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    invoice_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=not _IS_SQLITE)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")
    taxes: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("draft", "sent", "paid", "overdue", "cancelled", name="invoice_status"),
        nullable=False,
        default="draft",
        server_default="draft"
    )
    pdf_url: Mapped[str | None] = mapped_column(String(500))
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id", ondelete="SET NULL")
    )
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class InvoiceItem(Base):
    """Invoice line item."""

    __tablename__ = "invoice_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        Index("ix_invoice_items_invoice_id", "invoice_id") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    created_at: Mapped[datetime] = _timestamp_column()


class WaitlistEntry(Base):
    """Waitlist entry for course enrollment."""

    __tablename__ = "waitlist_entries"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_waitlist_entries_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_waitlist_entries_student_id", "student_id") if not _IS_SQLITE else None,
                Index("ix_waitlist_entries_course_id", "course_id") if not _IS_SQLITE else None,
                Index("ix_waitlist_entries_status_priority", "status", "priority") if not _IS_SQLITE else None,
                CheckConstraint("preferred_day >= 0 AND preferred_day <= 6", name="ck_waitlist_preferred_day_range") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    preferred_teacher_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="SET NULL")
    )
    preferred_day: Mapped[int | None] = mapped_column(Integer)  # 0-6 for Monday-Sunday
    preferred_time: Mapped[time | None] = mapped_column(Time)
    preferred_duration: Mapped[int | None] = mapped_column(Integer)  # 30, 45, or 60 minutes
    requested_at: Mapped[datetime] = _timestamp_column()
    status: Mapped[str] = mapped_column(
        Enum("waiting", "available", "notified", "converted", "expired", "cancelled", name="waitlist_status"),
        nullable=False,
        default="waiting",
        server_default="waiting"
    )
    priority: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    available_slot_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="SET NULL")
    )
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    converted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    converted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)

    student: Mapped["Student"] = sa_relationship("Student")
    course: Mapped["Course"] = sa_relationship("Course")
    preferred_teacher: Mapped["Teacher"] = sa_relationship("Teacher")
    converted_by: Mapped["User"] = sa_relationship("User")


class EnrollmentRenewal(Base):
    """Annual enrollment renewal invitation."""

    __tablename__ = "enrollment_renewals"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_enrollment_renewals_school_year_status", "school_id", "renewal_year", "status") if not _IS_SQLITE else None,
                Index("ix_enrollment_renewals_student_id", "student_id") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    previous_contract_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="SET NULL")
    )
    new_contract_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="SET NULL")
    )
    renewal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    renewal_period: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(
        Enum("pending", "confirmed", "declined", "expired", name="renewal_status"),
        nullable=False,
        default="pending",
        server_default="pending"
    )
    sent_at: Mapped[datetime] = _timestamp_column()
    reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    declined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_by_guardian_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guardians.id", ondelete="SET NULL")
    )
    decline_reason: Mapped[str | None] = mapped_column(Text())
    reserved_lesson_slot_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="SET NULL")
    )
    new_monthly_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    discount_offered: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), server_default="0.00")
    early_bird_discount: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notes: Mapped[str | None] = mapped_column(Text())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _timestamp_column()
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("renewal_batches.id", ondelete="SET NULL"))
    discount_tier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("renewal_discount_tiers.id", ondelete="SET NULL"))
    applied_discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), server_default="0.00")
    final_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    reminder_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    last_reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RenewalDiscountTier(Base):
    """Discount tiers for early bird renewals."""

    __tablename__ = "renewal_discount_tiers"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_renewal_discount_tiers_school_id_active", "school_id", "is_active") if not _IS_SQLITE else None,
                Index("ix_renewal_discount_tiers_school_id_priority", "school_id", "priority") if not _IS_SQLITE else None,
                CheckConstraint("discount_percentage >= 0 AND discount_percentage <= 100", name="ck_renewal_discount_tiers_percentage_range"),
                CheckConstraint("days_before_deadline > 0", name="ck_renewal_discount_tiers_days_positive"),
                CheckConstraint("priority >= 0", name="ck_renewal_discount_tiers_priority_positive"),
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    days_before_deadline: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)

    renewals: Mapped[list["EnrollmentRenewal"]] = sa_relationship("EnrollmentRenewal", back_populates="discount_tier")


class RenewalBatch(Base):
    """Batch processing for renewal invitations."""

    __tablename__ = "renewal_batches"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_renewal_batches_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
                Index("ix_renewal_batches_school_year", "school_id", "renewal_year") if not _IS_SQLITE else None,
                Index("ix_renewal_batches_deadline_date", "deadline_date") if not _IS_SQLITE else None,
                Index("ix_renewal_batches_scheduled_send_date", "scheduled_send_date") if not _IS_SQLITE else None,
                CheckConstraint("target_students > 0", name="ck_renewal_batches_target_positive"),
                CheckConstraint("base_discount_percentage >= 0 AND base_discount_percentage <= 100", name="ck_renewal_batches_discount_range"),
                CheckConstraint("reminder_days >= 0", name="ck_renewal_batches_reminder_days_positive"),
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    renewal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    renewal_period: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(
        Enum("draft", "scheduled", "processing", "sent", "completed", "cancelled", "paused", name="renewal_batch_status"),
        nullable=False,
        default="draft",
        server_default="draft"
    )
    target_students: Mapped[int | None] = mapped_column(Integer)
    processed_students: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    successful_invitations: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    failed_invitations: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    base_discount_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"), server_default="0.00")
    early_bird_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    deadline_date: Mapped[date] = mapped_column(Date(), nullable=False)
    reminder_days: Mapped[int] = mapped_column(Integer, nullable=False, default=7, server_default="7")
    auto_send_reminders: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    scheduled_send_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_send_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)

    renewals: Mapped[list["EnrollmentRenewal"]] = sa_relationship("EnrollmentRenewal", back_populates="batch")
    created_by: Mapped["User"] = sa_relationship("User")


# Add relationships to EnrollmentRenewal
EnrollmentRenewal.batch: Mapped[Optional["RenewalBatch"]] = sa_relationship("RenewalBatch", back_populates="renewals")
EnrollmentRenewal.discount_tier: Mapped[Optional["RenewalDiscountTier"]] = sa_relationship("RenewalDiscountTier", back_populates="renewals")
