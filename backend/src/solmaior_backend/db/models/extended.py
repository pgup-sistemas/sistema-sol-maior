"""Extended database models for new modules following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, UTC
from decimal import Decimal
from typing import List, Optional
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SQLEnum,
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

from solmaior_backend.db.base import Base
from solmaior_backend.db.models.core import _json_column, _timestamp_column, _utcnow
import os

_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
_DB_SCHEME = _DATABASE_URL.split(":", 1)[0]
_IS_SQLITE = _DB_SCHEME.startswith("sqlite")


# Enums for Schedule Module
class EventType(str, Enum):
    LESSON = "lesson"
    EVENT = "event"
    MEETING = "meeting"
    EXAM = "exam"
    HOLIDAY = "holiday"
    MAINTENANCE = "maintenance"


class EventStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"


class RecurrenceType(str, Enum):
    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


# Enums for Communication Module
class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketCategory(str, Enum):
    TECHNICAL = "technical"
    BILLING = "billing"
    ACADEMIC = "academic"
    GENERAL = "general"
    COMPLAINT = "complaint"
    SUGGESTION = "suggestion"


class MessageStatus(str, Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class NotificationType(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"
    WHATSAPP = "whatsapp"


class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"


# Enums for Reports Module
class ReportType(str, Enum):
    FINANCIAL = "financial"
    ACADEMIC = "academic"
    ATTENDANCE = "attendance"
    PERFORMANCE = "performance"
    ANALYTICS = "analytics"
    CUSTOM = "custom"


class ReportStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExportFormat(str, Enum):
    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"
    JSON = "json"


# Enums for Files Module
class FileType(str, Enum):
    DOCUMENT = "document"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    ARCHIVE = "archive"
    SPREADSHEET = "spreadsheet"
    PRESENTATION = "presentation"
    OTHER = "other"


class MaterialType(str, Enum):
    LESSON_PLAN = "lesson_plan"
    EXERCISE = "exercise"
    REFERENCE = "reference"
    AUDIO = "audio"
    VIDEO = "video"
    SHEET_MUSIC = "sheet_music"
    THEORY = "theory"
    PRACTICE = "practice"


class StorageProvider(str, Enum):
    LOCAL = "local"
    AWS_S3 = "aws_s3"
    GOOGLE_CLOUD = "google_cloud"
    AZURE = "azure"


class AccessLevel(str, Enum):
    PRIVATE = "private"
    INTERNAL = "internal"
    PUBLIC = "public"
    RESTRICTED = "restricted"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# Enums for Public Portal Module
class PageType(str, Enum):
    HOME = "home"
    ABOUT = "about"
    COURSES = "courses"
    BLOG = "blog"
    CONTACT = "contact"
    FAQ = "faq"
    EVENTS = "events"


class PublicContentStatus(str, Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class PublicContentType(str, Enum):
    BANNER = "banner"
    COURSE_HIGHLIGHT = "course_highlight"
    TESTIMONIAL = "testimonial"
    NEWS = "news"
    EVENT = "event"
    LIBRARY_ITEM = "library_item"


class PublicContentChangeType(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    ROLLBACK = "rollback"


class ContentType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    GALLERY = "gallery"
    FORM = "form"
    TESTIMONIAL = "testimonial"
    COURSE_LIST = "course_list"
    EVENT_LIST = "event_list"


class ContactStatus(str, Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    RESPONDED = "responded"
    CLOSED = "closed"
    SPAM = "spam"


class LeadStatus(str, Enum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    LOST = "lost"
    ARCHIVED = "archived"


# Schedule Models
class CalendarEvent(Base):
    """Calendar events for scheduling and time management."""

    __tablename__ = "calendar_events"
    __table_args__ = (
        Index("ix_calendar_events_school_id_start_time", "school_id", "start_time") if not _IS_SQLITE else None,
        Index("ix_calendar_events_teacher_id_start_time", "teacher_id", "start_time") if not _IS_SQLITE else None,
        Index("ix_calendar_events_room_id_start_time", "room_id", "start_time") if not _IS_SQLITE else None,
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    event_type: Mapped[str] = mapped_column(SQLEnum(EventType), nullable=False)
    status: Mapped[str] = mapped_column(SQLEnum(EventStatus), nullable=False, default=EventStatus.SCHEDULED)
    
    # Timing
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="America/Sao_Paulo")
    
    # Recurrence
    recurrence_type: Mapped[str] = mapped_column(SQLEnum(RecurrenceType), nullable=False, default=RecurrenceType.NONE)
    recurrence_pattern: Mapped[str | None] = mapped_column(Text())
    recurrence_end_date: Mapped[date | None] = mapped_column(Date())
    
    # Location/Resources
    location: Mapped[str | None] = mapped_column(String(255))
    room_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("rooms.id"))
    teacher_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    course_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("courses.id"))
    student_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("students.id"))
    
    # Metadata
    color_hex: Mapped[str] = mapped_column(String(7), default="#3B82F6")
    is_all_day: Mapped[bool] = mapped_column(Boolean, default=False)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    max_participants: Mapped[int | None] = mapped_column(Integer)
    current_participants: Mapped[int] = mapped_column(Integer, default=0)
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicBanner(Base):
    """Hero/banner content for the landing page."""

    __tablename__ = "public_banners"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_banners_school_status", "school_id", "status") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subtitle: Mapped[str] = mapped_column(Text(), nullable=True)
    cta_text: Mapped[str | None] = mapped_column(String(150))
    cta_url: Mapped[str | None] = mapped_column(String(500))

    background_image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    background_image: Mapped["FileUpload | None"] = sa_relationship(
        "FileUpload", foreign_keys=[background_image_id], lazy="joined"
    )

    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False, default=PublicContentStatus.DRAFT)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))

    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicCourseHighlight(Base):
    """Highlighted courses displayed on the landing page."""

    __tablename__ = "public_course_highlights"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_course_highlights_school_order", "school_id", "display_order") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))

    course_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("courses.id", ondelete="SET NULL"))
    headline: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    media_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    media: Mapped["FileUpload | None"] = sa_relationship(
        "FileUpload", foreign_keys=[media_id], lazy="joined"
    )
    course: Mapped["Course | None"] = sa_relationship("Course")

    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False, default=PublicContentStatus.DRAFT)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))

    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicTestimonial(Base):
    """Testimonials curated for the public site."""

    __tablename__ = "public_testimonials"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_testimonials_school_status", "school_id", "status") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))

    source_type: Mapped[str] = mapped_column(String(50), nullable=False, default="custom")
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_role: Mapped[str | None] = mapped_column(String(100))
    quote: Mapped[str] = mapped_column(Text(), nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer)

    avatar_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False, default=PublicContentStatus.DRAFT)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))

    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicNews(Base):
    """News posts / announcements."""

    __tablename__ = "public_news"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_news_school_status", "school_id", "status") if not _IS_SQLITE else None,
                sa.UniqueConstraint("school_id", "slug", name="uq_public_news_school_slug") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))

    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=_IS_SQLITE)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text())
    body: Mapped[str] = mapped_column(Text(), nullable=False)
    reading_time_minutes: Mapped[int | None] = mapped_column(Integer)

    cover_image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    tags: Mapped[List[str]] = _json_column(default=list)

    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False, default=PublicContentStatus.DRAFT)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))

    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicEventContent(Base):
    """Event entries exposed on the public site."""

    __tablename__ = "public_events_content"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_events_content_school_start", "school_id", "start_at") if not _IS_SQLITE else None,
                sa.UniqueConstraint("school_id", "slug", name="uq_public_events_school_slug") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))

    recital_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("recitals.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text(), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    location: Mapped[str | None] = mapped_column(String(255))
    registration_url: Mapped[str | None] = mapped_column(String(500))
    ticket_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False, default=PublicContentStatus.DRAFT)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))

    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicLibraryItem(Base):
    """Library items highlighted on the public site."""

    __tablename__ = "public_library_items"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_library_items_school_category", "school_id", "category") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))

    material_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("educational_materials.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    category: Mapped[str | None] = mapped_column(String(100))
    download_url: Mapped[str | None] = mapped_column(String(500))

    preview_image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))

    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False, default=PublicContentStatus.DRAFT)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))

    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicContentVersion(Base):
    """Version history for public content entries."""

    __tablename__ = "public_content_versions"
    __table_args__ = tuple(
        filter(
            None,
            [
                Index("ix_public_content_versions_type_id", "content_type", "content_id") if not _IS_SQLITE else None,
            ],
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_type: Mapped[PublicContentType] = mapped_column(SQLEnum(PublicContentType), nullable=False)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    payload: Mapped[dict] = _json_column(default=dict)
    change_type: Mapped[PublicContentChangeType] = mapped_column(SQLEnum(PublicContentChangeType), nullable=False)
    status: Mapped[PublicContentStatus] = mapped_column(SQLEnum(PublicContentStatus), nullable=False)

    school_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"))
    changed_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = _timestamp_column()


class Availability(Base):
    """Resource availability for scheduling."""

    __tablename__ = "availability"
    __table_args__ = (
        Index("ix_availability_school_id_teacher_id", "school_id", "teacher_id") if not _IS_SQLITE else None,
        Index("ix_availability_room_id_start_time", "room_id", "start_time") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Resource identification
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'teacher', 'room', 'equipment'
    resource_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    teacher_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    room_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("rooms.id"))
    
    # Time slots
    day_of_week: Mapped[int] = mapped_column(Integer)  # 0-6 (Sunday-Saturday)
    start_time: Mapped[time] = mapped_column(Time(), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(), nullable=False)
    
    # Availability status
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Date range for temporary availability
    valid_from: Mapped[date | None] = mapped_column(Date())
    valid_until: Mapped[date | None] = mapped_column(Date())
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Booking(Base):
    """Bookings for lessons, events, and resources."""

    __tablename__ = "bookings"
    __table_args__ = (
        Index("ix_bookings_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
        Index("ix_bookings_student_id_start_time", "student_id", "start_time") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Booking details
    booking_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'lesson', 'event', 'room'
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    status: Mapped[str] = mapped_column(SQLEnum(BookingStatus), nullable=False, default=BookingStatus.PENDING)
    
    # Timing
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Participants
    student_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("students.id"))
    teacher_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    room_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("rooms.id"))
    course_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("courses.id"))
    
    # Booking information
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    currency: Mapped[str] = mapped_column(String(3), default="BRL")
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False)
    payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("payments.id"))
    
    # Notes and cancellation
    notes: Mapped[str | None] = mapped_column(Text())
    cancellation_reason: Mapped[str | None] = mapped_column(Text())
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    confirmed_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# Communication Models
class Ticket(Base):
    """Support tickets for customer service."""

    __tablename__ = "tickets"
    __table_args__ = (
        Index("ix_tickets_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
        Index("ix_tickets_customer_id_created", "customer_id", "created_at") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Ticket details
    ticket_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=not _IS_SQLITE)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text(), nullable=False)
    status: Mapped[str] = mapped_column(SQLEnum(TicketStatus), nullable=False, default=TicketStatus.OPEN)
    priority: Mapped[str] = mapped_column(SQLEnum(TicketPriority), nullable=False, default=TicketPriority.MEDIUM)
    category: Mapped[str] = mapped_column(SQLEnum(TicketCategory), nullable=False)
    
    # Customer information
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    customer_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'student', 'guardian', 'teacher'
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Assignment
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Resolution
    resolution: Mapped[str | None] = mapped_column(Text())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Metadata
    tags: Mapped[List[str]] = _json_column(default=list)
    attachments: Mapped[List[str]] = _json_column(default=list)
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(Base):
    """Messages within tickets and conversations."""

    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_ticket_id_created", "ticket_id", "created_at") if not _IS_SQLITE else None,
        Index("ix_messages_sender_id_created", "sender_id", "created_at") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Message content
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    message_type: Mapped[str] = mapped_column(String(50), default="text")  # 'text', 'html', 'attachment'
    status: Mapped[str] = mapped_column(SQLEnum(MessageStatus), nullable=False, default=MessageStatus.SENT)
    
    # Sender information
    sender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sender_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'user', 'student', 'guardian', 'teacher'
    sender_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sender_email: Mapped[str] = mapped_column(String(255), nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False)  # Internal note vs customer message
    
    # Read status
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Attachments
    attachments: Mapped[List[dict]] = _json_column(default=list)
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Notification(Base):
    """Notifications for users across different channels."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_school_id_recipient_id", "school_id", "recipient_id") if not _IS_SQLITE else None,
        Index("ix_notifications_status_created", "status", "created_at") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Recipient information
    recipient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    recipient_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'user', 'student', 'guardian', 'teacher'
    recipient_email: Mapped[str | None] = mapped_column(String(255))
    recipient_phone: Mapped[str | None] = mapped_column(String(20))
    
    # Notification content
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    notification_type: Mapped[str] = mapped_column(SQLEnum(NotificationType), nullable=False)
    channel: Mapped[str] = mapped_column(String(50), nullable=False)  # 'email', 'sms', 'push', 'in_app'
    
    # Status tracking
    status: Mapped[str] = mapped_column(SQLEnum(NotificationStatus), nullable=False, default=NotificationStatus.PENDING)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Scheduling
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Metadata
    template_id: Mapped[str | None] = mapped_column(String(100))
    template_data: Mapped[dict] = _json_column(default=dict)
    priority: Mapped[int] = mapped_column(Integer, default=0)  # Higher number = higher priority
    
    # System fields
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Conversation(Base):
    """Conversations for direct messaging."""

    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_school_id_participants", "school_id", "participants") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Conversation details
    title: Mapped[str | None] = mapped_column(String(255))
    is_group: Mapped[bool] = mapped_column(Boolean, default=False)
    participants: Mapped[List[uuid.UUID]] = _json_column(default=list)  # List of user IDs
    
    # Last message info
    last_message_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    last_message_content: Mapped[str | None] = mapped_column(Text())
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_message_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    
    # Unread counts
    unread_counts: Mapped[dict] = _json_column(default=dict)  # {user_id: count}
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class DirectMessage(Base):
    """Direct messages in conversations."""

    __tablename__ = "direct_messages"
    __table_args__ = (
        Index("ix_direct_messages_conversation_id_created", "conversation_id", "created_at") if not _IS_SQLITE else None,
        Index("ix_direct_messages_sender_id_created", "sender_id", "created_at") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Message content
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    message_type: Mapped[str] = mapped_column(String(50), default="text")
    
    # Sender information
    sender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sender_name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Message status
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    
    # Attachments
    attachments: Mapped[List[dict]] = _json_column(default=list)
    
    # Read receipts
    read_by: Mapped[List[uuid.UUID]] = _json_column(default=list)
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# Reports Models
class ReportRequest(Base):
    """Report generation requests."""

    __tablename__ = "report_requests"
    __table_args__ = (
        Index("ix_report_requests_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Report details
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    report_type: Mapped[str] = mapped_column(SQLEnum(ReportType), nullable=False)
    status: Mapped[str] = mapped_column(SQLEnum(ReportStatus), nullable=False, default=ReportStatus.PENDING)
    
    # Report parameters
    parameters: Mapped[dict] = _json_column(default=dict)
    filters: Mapped[dict] = _json_column(default=dict)
    
    # Output configuration
    export_format: Mapped[str] = mapped_column(SQLEnum(ExportFormat), nullable=False, default=ExportFormat.PDF)
    template_id: Mapped[str | None] = mapped_column(String(100))
    
    # Scheduling
    is_scheduled: Mapped[bool] = mapped_column(Boolean, default=False)
    schedule_pattern: Mapped[str | None] = mapped_column(String(100))  # Cron expression
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Results
    file_path: Mapped[str | None] = mapped_column(String(500))
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    download_url: Mapped[str | None] = mapped_column(String(500))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Processing info
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text())
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Dashboard(Base):
    """Analytics dashboards."""

    __tablename__ = "dashboards"
    __table_args__ = (
        Index("ix_dashboards_school_id_is_active", "school_id", "is_active") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Dashboard details
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    layout: Mapped[dict] = _json_column(default=dict)  # Dashboard layout configuration
    
    # Dashboard configuration
    widgets: Mapped[List[dict]] = _json_column(default=list)  # List of widget configurations
    filters: Mapped[dict] = _json_column(default=dict)  # Default filters
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Refresh settings
    auto_refresh: Mapped[bool] = mapped_column(Boolean, default=False)
    refresh_interval: Mapped[int] = mapped_column(Integer, default=300)  # seconds
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)
    last_refreshed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KPIDefinition(Base):
    """KPI definitions for analytics."""

    __tablename__ = "kpi_definitions"
    __table_args__ = (
        Index("ix_kpi_definitions_school_id_category", "school_id", "category") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # KPI details
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # KPI configuration
    formula: Mapped[str] = mapped_column(Text(), nullable=False)  # SQL or calculation formula
    data_source: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(50))  # '%', 'R$', 'count', etc.
    
    # Target and thresholds
    target_value: Mapped[Decimal | None] = mapped_column(Numeric(15, 4))
    warning_threshold: Mapped[Decimal | None] = mapped_column(Numeric(15, 4))
    critical_threshold: Mapped[Decimal | None] = mapped_column(Numeric(15, 4))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class ExportRequest(Base):
    """Data export requests."""

    __tablename__ = "export_requests"
    __table_args__ = (
        Index("ix_export_requests_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Export details
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    export_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(SQLEnum(ReportStatus), nullable=False, default=ReportStatus.PENDING)
    
    # Export configuration
    data_source: Mapped[str] = mapped_column(String(100), nullable=False)
    filters: Mapped[dict] = _json_column(default=dict)
    columns: Mapped[List[str]] = _json_column(default=list)
    
    # Output configuration
    export_format: Mapped[str] = mapped_column(SQLEnum(ExportFormat), nullable=False, default=ExportFormat.CSV)
    
    # Results
    file_path: Mapped[str | None] = mapped_column(String(500))
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    download_url: Mapped[str | None] = mapped_column(String(500))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Processing info
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text())
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# Files Models
class FileUpload(Base):
    """Uploaded files storage metadata."""

    __tablename__ = "file_uploads"
    __table_args__ = (
        Index("ix_file_uploads_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
        Index("ix_file_uploads_school_id_file_type", "school_id", "file_type") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # File information
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_type: Mapped[str] = mapped_column(SQLEnum(FileType), nullable=False)
    
    # Storage information
    storage_provider: Mapped[str] = mapped_column(SQLEnum(StorageProvider), nullable=False, default=StorageProvider.LOCAL)
    storage_path: Mapped[str | None] = mapped_column(String(500))
    checksum: Mapped[str | None] = mapped_column(String(64))  # SHA-256
    
    # Access control
    access_level: Mapped[str] = mapped_column(SQLEnum(AccessLevel), nullable=False, default=AccessLevel.PRIVATE)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    password_protected: Mapped[bool] = mapped_column(Boolean, default=False)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    
    # Processing status
    status: Mapped[str] = mapped_column(SQLEnum(ProcessingStatus), nullable=False, default=ProcessingStatus.PENDING)
    processing_status: Mapped[str | None] = mapped_column(String(100))
    
    # Thumbnails and previews
    thumbnail_path: Mapped[str | None] = mapped_column(String(500))
    preview_path: Mapped[str | None] = mapped_column(String(500))
    has_thumbnail: Mapped[bool] = mapped_column(Boolean, default=False)
    has_preview: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Metadata
    category: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text())
    tags: Mapped[List[str]] = _json_column(default=list)
    file_metadata: Mapped[dict] = _json_column(default=dict)
    
    # Expiration
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # System fields
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Relationships
    school: Mapped["School"] = sa_relationship("School", back_populates="uploads")
    uploader: Mapped["User"] = sa_relationship("User", back_populates="uploads")


class Material(Base):
    """Educational materials and resources."""

    __tablename__ = "materials"
    __table_args__ = (
        Index("ix_materials_school_id_material_type", "school_id", "material_type") if not _IS_SQLITE else None,
        Index("ix_materials_school_id_subject", "school_id", "subject") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Material details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    material_type: Mapped[str] = mapped_column(SQLEnum(MaterialType), nullable=False)
    
    # Educational context
    subject: Mapped[str | None] = mapped_column(String(100))
    grade_level: Mapped[str | None] = mapped_column(String(50))
    difficulty_level: Mapped[str | None] = mapped_column(String(50))
    
    # Associated entities
    course_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("courses.id"))
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("lessons.id"))
    
    # Content
    content: Mapped[str | None] = mapped_column(Text())
    content_url: Mapped[str | None] = mapped_column(String(500))
    file_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    
    # Organization
    folder_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("folders.id"))
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    
    # Access control
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Ratings and reviews
    average_rating: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=Decimal('0.00'))
    rating_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Usage tracking
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    view_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Metadata
    tags: Mapped[List[str]] = _json_column(default=list)
    file_metadata: Mapped[dict] = _json_column(default=dict)
    
    # Approval workflow
    status: Mapped[str] = mapped_column(String(50), default="draft")  # 'draft', 'pending_approval', 'approved', 'rejected'
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text())
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Folder(Base):
    """Folder organization for files and materials."""

    __tablename__ = "folders"
    __table_args__ = (
        Index("ix_folders_school_id_parent_id", "school_id", "parent_id") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Folder details
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    
    # Hierarchy
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("folders.id"))
    path: Mapped[str] = mapped_column(String(1000), nullable=False)  # Full path
    level: Mapped[int] = mapped_column(Integer, default=0)
    
    # Access control
    access_level: Mapped[str] = mapped_column(SQLEnum(AccessLevel), nullable=False, default=AccessLevel.PRIVATE)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class FileShare(Base):
    """File sharing permissions and links."""

    __tablename__ = "file_shares"
    __table_args__ = (
        Index("ix_file_shares_file_id_shared_with", "file_id", "shared_with_id") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # File and sharing details
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("file_uploads.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    share_token: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=not _IS_SQLITE)
    
    # Sharing configuration
    access_level: Mapped[str] = mapped_column(SQLEnum(AccessLevel), nullable=False)
    can_download: Mapped[bool] = mapped_column(Boolean, default=True)
    can_view: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Recipients
    shared_with_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # Specific user
    shared_with_type: Mapped[str | None] = mapped_column(String(50))  # 'user', 'public', 'group'
    shared_with_email: Mapped[str | None] = mapped_column(String(255))
    
    # Expiration
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Usage tracking
    access_count: Mapped[int] = mapped_column(Integer, default=0)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# Public Portal Models
class PublicPage(Base):
    """Public pages for the website."""

    __tablename__ = "public_pages"
    __table_args__ = (
        Index("ix_public_pages_school_id_slug", "school_id", "slug") if not _IS_SQLITE else None,
        Index("ix_public_pages_school_id_page_type", "school_id", "page_type") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Page details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str | None] = mapped_column(Text())
    excerpt: Mapped[str | None] = mapped_column(Text())
    
    # Page configuration
    page_type: Mapped[str] = mapped_column(SQLEnum(PageType), nullable=False)
    template: Mapped[str] = mapped_column(String(100), default="default")
    
    # SEO
    meta_title: Mapped[str | None] = mapped_column(String(255))
    meta_description: Mapped[str | None] = mapped_column(Text())
    meta_keywords: Mapped[str | None] = mapped_column(Text())
    
    # Navigation
    show_in_menu: Mapped[bool] = mapped_column(Boolean, default=True)
    menu_order: Mapped[int] = mapped_column(Integer, default=0)
    menu_label: Mapped[str | None] = mapped_column(String(100))
    
    # Status
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Featured image
    featured_image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class ContentBlock(Base):
    """Content blocks for page composition."""

    __tablename__ = "content_blocks"
    __table_args__ = (
        Index("ix_content_blocks_page_id_order", "page_id", "order_index") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public_pages.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Block details
    block_type: Mapped[str] = mapped_column(SQLEnum(ContentType), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255))
    content: Mapped[str | None] = mapped_column(Text())
    
    # Layout
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    column_span: Mapped[int] = mapped_column(Integer, default=12)  # Bootstrap grid system
    is_full_width: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Configuration
    settings: Mapped[dict] = _json_column(default=dict)
    css_classes: Mapped[List[str]] = _json_column(default=list)
    
    # Media
    image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    video_url: Mapped[str | None] = mapped_column(String(500))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class Testimonial(Base):
    """Customer testimonials."""

    __tablename__ = "testimonials"
    __table_args__ = (
        Index("ix_testimonials_school_id_is_featured", "school_id", "is_featured") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Testimonial details
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_email: Mapped[str | None] = mapped_column(String(255))
    customer_role: Mapped[str | None] = mapped_column(String(100))
    customer_company: Mapped[str | None] = mapped_column(String(255))
    
    # Content
    testimonial_text: Mapped[str] = mapped_column(Text(), nullable=False)
    rating: Mapped[int] = mapped_column(Integer)  # 1-5 stars
    
    # Media
    photo_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    
    # Status
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Verification
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class PublicEvent(Base):
    """Public events and registrations."""

    __tablename__ = "public_events"
    __table_args__ = (
        Index("ix_public_events_school_id_start_date", "school_id", "start_date") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Event details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text(), nullable=False)
    short_description: Mapped[str | None] = mapped_column(Text())
    
    # Timing
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="America/Sao_Paulo")
    
    # Location
    location: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text())
    is_online: Mapped[bool] = mapped_column(Boolean, default=False)
    meeting_url: Mapped[str | None] = mapped_column(String(500))
    
    # Registration
    requires_registration: Mapped[bool] = mapped_column(Boolean, default=False)
    max_participants: Mapped[int | None] = mapped_column(Integer)
    current_participants: Mapped[int] = mapped_column(Integer, default=0)
    registration_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Pricing
    is_free: Mapped[bool] = mapped_column(Boolean, default=True)
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    currency: Mapped[str] = mapped_column(String(3), default="BRL")
    
    # Status
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_cancelled: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Media
    banner_image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class EventRegistration(Base):
    """Event registrations."""

    __tablename__ = "event_registrations"
    __table_args__ = (
        Index("ix_event_registrations_event_id_email", "event_id", "email") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public_events.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Registrant information
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    
    # Additional information
    company: Mapped[str | None] = mapped_column(String(255))
    job_title: Mapped[str | None] = mapped_column(String(255))
    message: Mapped[str | None] = mapped_column(Text())
    
    # Registration details
    registration_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    status: Mapped[str] = mapped_column(String(50), default="registered")  # 'registered', 'confirmed', 'cancelled', 'attended'
    
    # Payment (if applicable)
    payment_status: Mapped[str | None] = mapped_column(String(50))
    payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    
    # Communication
    confirmation_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmation_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class ContactFormSubmission(Base):
    """Contact form submissions."""

    __tablename__ = "contact_form_submissions"
    __table_args__ = (
        Index("ix_contact_form_submissions_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Contact information
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    
    # Message details
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text(), nullable=False)
    contact_reason: Mapped[str | None] = mapped_column(String(100))
    
    # Status
    status: Mapped[str] = mapped_column(SQLEnum(ContactStatus), nullable=False, default=ContactStatus.NEW)
    
    # Processing
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    notes: Mapped[str | None] = mapped_column(Text())
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    responded_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))


class Lead(Base):
    """Sales and marketing leads."""

    __tablename__ = "leads"
    __table_args__ = (
        Index("ix_leads_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
        Index("ix_leads_school_id_source", "school_id", "source") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Lead information
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    
    # Company/organization
    company: Mapped[str | None] = mapped_column(String(255))
    job_title: Mapped[str | None] = mapped_column(String(255))
    
    # Lead details
    source: Mapped[str] = mapped_column(String(100), nullable=False)  # 'website', 'referral', 'social', 'event', etc.
    campaign: Mapped[str | None] = mapped_column(String(100))
    medium: Mapped[str | None] = mapped_column(String(100))
    
    # Interests
    interests: Mapped[List[str]] = _json_column(default=list)
    course_interests: Mapped[List[str]] = _json_column(default=list)
    
    # Status and scoring
    status: Mapped[str] = mapped_column(SQLEnum(LeadStatus), nullable=False, default=LeadStatus.NEW)
    lead_score: Mapped[int] = mapped_column(Integer, default=0)
    
    # Communication
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_follow_up: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Assignment
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Notes and history
    notes: Mapped[str | None] = mapped_column(Text())
    custom_fields: Mapped[dict] = _json_column(default=dict)
    
    # Conversion
    converted_to_student: Mapped[bool] = mapped_column(Boolean, default=False)
    student_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("students.id"))
    converted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class NewsletterSubscription(Base):
    """Newsletter subscriptions."""

    __tablename__ = "newsletter_subscriptions"
    __table_args__ = (
        Index("ix_newsletter_subscriptions_school_id_email", "school_id", "email") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Subscriber information
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(100))
    last_name: Mapped[str | None] = mapped_column(String(100))
    
    # Subscription details
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    subscription_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    
    # Preferences
    interests: Mapped[List[str]] = _json_column(default=list)
    preferred_language: Mapped[str] = mapped_column(String(10), default="pt")
    
    # Communication
    confirmation_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    unsubscribe_token: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    
    # Unsubscription
    is_unsubscribed: Mapped[bool] = mapped_column(Boolean, default=False)
    unsubscribed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    unsubscribe_reason: Mapped[str | None] = mapped_column(Text())
    
    # Source
    source: Mapped[str | None] = mapped_column(String(100))  # 'website', 'event', 'import', etc.
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class FAQItem(Base):
    """FAQ items."""

    __tablename__ = "faq_items"
    __table_args__ = (
        Index("ix_faq_items_school_id_category", "school_id", "category") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # FAQ details
    question: Mapped[str] = mapped_column(Text(), nullable=False)
    answer: Mapped[str] = mapped_column(Text(), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100))
    
    # Ordering and display
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Status
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # System fields
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class BlogPost(Base):
    """Blog posts."""

    __tablename__ = "blog_posts"
    __table_args__ = (
        Index("ix_blog_posts_school_id_slug", "school_id", "slug") if not _IS_SQLITE else None,
        Index("ix_blog_posts_school_id_published_at", "school_id", "published_at") if not _IS_SQLITE else None,
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Post details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    excerpt: Mapped[str | None] = mapped_column(Text())
    
    # SEO
    meta_title: Mapped[str | None] = mapped_column(String(255))
    meta_description: Mapped[str | None] = mapped_column(Text())
    meta_keywords: Mapped[str | None] = mapped_column(Text())
    
    # Author
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    author_name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Categories and tags
    categories: Mapped[List[str]] = _json_column(default=list)
    tags: Mapped[List[str]] = _json_column(default=list)
    
    # Featured image
    featured_image_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("file_uploads.id"))
    
    # Status
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Analytics
    view_count: Mapped[int] = mapped_column(Integer, default=0)
    read_time_minutes: Mapped[int] = mapped_column(Integer, default=5)
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# ===== FASE 2: RECITALS E RESCHEDULES =====


class Recital(Base):
    """Recital/Performance event model."""

    __tablename__ = "recitals"
    __table_args__ = tuple(filter(None, [
        Index("ix_recitals_school_id_status", "school_id", "status") if not _IS_SQLITE else None,
        Index("ix_recitals_date", "date") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Recital details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=not _IS_SQLITE)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(Text())
    
    # Type and capacity
    type: Mapped[str] = mapped_column(
        String(20),
        default="mixed",
        server_default="mixed"
    )
    capacity: Mapped[int | None] = mapped_column(Integer)
    
    # Fees
    base_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")
    registration_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Status
    status: Mapped[str] = mapped_column(
        String(30),
        default="draft",
        server_default="draft"
    )
    
    # Media
    poster_url: Mapped[str | None] = mapped_column(String(500))
    program_pdf_url: Mapped[str | None] = mapped_column(String(500))
    
    # Creator
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class RecitalParticipant(Base):
    """Recital participant model."""

    __tablename__ = "recital_participants"
    __table_args__ = tuple(filter(None, [
        UniqueConstraint("recital_id", "student_id", name="uq_recital_participants_recital_student"),
        Index("ix_recital_participants_recital_id_student_id", "recital_id", "student_id") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recitals.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    guardian_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guardians.id", ondelete="SET NULL")
    )

    # Confirmation
    confirmation_status: Mapped[str] = mapped_column(
        String(20),
        default="invited",
        server_default="invited"
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Performance details
    performance_type: Mapped[str] = mapped_column(
        String(20),
        default="solo",
        server_default="solo"
    )
    performance_order: Mapped[int | None] = mapped_column(Integer)
    piece_title: Mapped[str | None] = mapped_column(String(255))
    piece_composer: Mapped[str | None] = mapped_column(String(255))

    # Fees
    additional_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")
    payment_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending"
    )
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id", ondelete="SET NULL")
    )

    # Notes
    notes: Mapped[str | None] = mapped_column(Text())

    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class RecitalWaitlist(Base):
    """Waitlist for recital capacity management."""

    __tablename__ = "recital_waitlist"
    __table_args__ = tuple(filter(None, [
        UniqueConstraint("recital_id", "student_id", name="uq_recital_waitlist_recital_student"),
        Index("ix_recital_waitlist_recital_id_priority", "recital_id", "priority") if not _IS_SQLITE else None,
        Index("ix_recital_waitlist_recital_id_requested_at", "recital_id", "requested_at") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recitals.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    guardian_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guardians.id", ondelete="SET NULL")
    )

    # Waitlist details
    status: Mapped[str] = mapped_column(
        String(20),
        default="waiting",
        server_default="waiting"
    )  # waiting, notified, converted, expired, cancelled

    priority: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    # Performance preferences (same as participant)
    performance_type: Mapped[str] = mapped_column(
        String(20),
        default="solo",
        server_default="solo"
    )
    piece_title: Mapped[str | None] = mapped_column(String(255))
    piece_composer: Mapped[str | None] = mapped_column(String(255))
    additional_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")

    # Notification tracking
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    converted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    converted_to_participant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("recital_participants.id", ondelete="SET NULL")
    )

    # Expiration
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Notes and preferences
    notes: Mapped[str | None] = mapped_column(Text())
    special_requests: Mapped[str | None] = mapped_column(Text())

    # System fields
    requested_at: Mapped[datetime] = _timestamp_column()
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class LessonReschedule(Base):
    """Lesson reschedule request model."""

    __tablename__ = "lesson_reschedules"
    __table_args__ = tuple(filter(None, [
        Index("ix_lesson_reschedules_school_id_status", "school_id", "approval_status") if not _IS_SQLITE else None,
        Index("ix_lesson_reschedules_original_lesson_id", "original_lesson_id") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    ticket_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tickets.id", ondelete="SET NULL")
    )
    original_lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    new_lesson_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lessons.id", ondelete="SET NULL")
    )
    
    # Request details
    initiated_by: Mapped[str] = mapped_column(String(20), nullable=False)  # student, teacher, school
    requested_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    justification: Mapped[str] = mapped_column(Text(), nullable=False)
    
    # Approval
    approval_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending"
    )
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # New lesson details
    new_date: Mapped[date | None] = mapped_column(Date)
    new_start_time: Mapped[time | None] = mapped_column(Time)
    new_end_time: Mapped[time | None] = mapped_column(Time)
    new_room_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="SET NULL")
    )
    reason_for_decline: Mapped[str | None] = mapped_column(Text())
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# ===== FASE 3: CERTIFICATES E MATERIALS =====


class Certificate(Base):
    """Student certificate model."""

    __tablename__ = "certificates"
    __table_args__ = tuple(filter(None, [
        UniqueConstraint("code", name="uq_certificates_code"),
        Index("ix_certificates_code", "code") if not _IS_SQLITE else None,
        Index("ix_certificates_student_id", "student_id") if not _IS_SQLITE else None,
    ]))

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
    
    # Certificate details
    issue_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=not _IS_SQLITE)
    validation_url: Mapped[str | None] = mapped_column(String(500))
    pdf_file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    hours_completed: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    grade: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    
    # Issuer
    issued_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    template_used: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text())
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()


class EducationalMaterial(Base):
    """Educational material model."""

    __tablename__ = "educational_materials"
    __table_args__ = tuple(filter(None, [
        Index("ix_educational_materials_school_id_active", "school_id", "is_active") if not _IS_SQLITE else None,
        Index("ix_educational_materials_course_id", "course_id") if not _IS_SQLITE else None,
        Index("ix_educational_materials_is_paid", "is_paid") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Material details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    category: Mapped[str] = mapped_column(String(20), default="sheet_music", server_default="sheet_music")
    
    # File details
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    file_type: Mapped[str | None] = mapped_column(String(50))
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    
    # Pricing
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), server_default="0.00")
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    
    # Visibility
    visible_to_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    visible_to_students: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    
    # Stats
    download_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    
    # Relationships
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    course_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("courses.id", ondelete="SET NULL"), index=not _IS_SQLITE
    )
    
    # Tags
    tags: Mapped[List[str]] = _json_column(default=list)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


class MaterialPurchase(Base):
    """Material purchase record."""

    __tablename__ = "material_purchases"
    __table_args__ = tuple(filter(None, [
        UniqueConstraint("material_id", "student_id", name="uq_material_purchases_material_student"),
        Index("ix_material_purchases_material_id", "material_id") if not _IS_SQLITE else None,
        Index("ix_material_purchases_student_id", "student_id") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    material_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("educational_materials.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    purchased_at: Mapped[datetime] = _timestamp_column()


class PublicResource(Base):
    """Public resource model."""

    __tablename__ = "public_resources"
    __table_args__ = tuple(filter(None, [
        Index("ix_public_resources_school_id_published", "school_id", "published") if not _IS_SQLITE else None,
    ]))

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False, index=not _IS_SQLITE
    )
    
    # Resource details
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    resource_type: Mapped[str] = mapped_column(String(20), nullable=False)  # pdf, video, audio, link, article
    
    # File/URL
    file_url: Mapped[str | None] = mapped_column(String(500))
    external_url: Mapped[str | None] = mapped_column(String(500))
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    
    # Stats
    views_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    
    # Uploader
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    
    # Publishing
    published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Tags
    tags: Mapped[List[str]] = _json_column(default=list)
    
    # System fields
    created_at: Mapped[datetime] = _timestamp_column()
    updated_at: Mapped[datetime] = _timestamp_column(include_onupdate=True)


# Add relationships to existing models
# These would be added to the respective relationship definitions in core.py
# For now, they're defined here for completeness
