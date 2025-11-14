"""Pydantic schemas for CMS public content management."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from solmaior_backend.db.models.extended import (
    PublicContentChangeType,
    PublicContentStatus,
    PublicContentType,
)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


class _StatusMixin(BaseModel):
    """Shared fields for content status management."""

    status: PublicContentStatus = PublicContentStatus.DRAFT
    published_at: Optional[datetime] = None


class _ResponseMixin(BaseModel):
    """Fields returned on responses."""

    id: UUID
    school_id: Optional[UUID] = None
    created_by_id: UUID
    updated_by_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Banner schemas
# ---------------------------------------------------------------------------


class PublicBannerBase(_StatusMixin):
    title: str = Field(..., max_length=255)
    subtitle: Optional[str] = None
    cta_text: Optional[str] = Field(None, max_length=150)
    cta_url: Optional[str] = Field(None, max_length=500)
    background_image_id: Optional[UUID] = None


class PublicBannerCreate(PublicBannerBase):
    pass


class PublicBannerUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    subtitle: Optional[str] = None
    cta_text: Optional[str] = Field(None, max_length=150)
    cta_url: Optional[str] = Field(None, max_length=500)
    background_image_id: Optional[UUID] = None
    status: Optional[PublicContentStatus] = None


class PublicBannerResponse(PublicBannerBase, _ResponseMixin):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Course highlight schemas
# ---------------------------------------------------------------------------


class PublicCourseHighlightBase(_StatusMixin):
    course_id: Optional[UUID] = None
    headline: str = Field(..., max_length=200)
    description: Optional[str] = None
    display_order: int = Field(0, ge=0)
    media_id: Optional[UUID] = None


class PublicCourseHighlightCreate(PublicCourseHighlightBase):
    pass


class PublicCourseHighlightUpdate(BaseModel):
    course_id: Optional[UUID] = None
    headline: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    display_order: Optional[int] = Field(None, ge=0)
    media_id: Optional[UUID] = None
    status: Optional[PublicContentStatus] = None


class PublicCourseHighlightResponse(PublicCourseHighlightBase, _ResponseMixin):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Testimonial schemas
# ---------------------------------------------------------------------------


class PublicTestimonialBase(_StatusMixin):
    source_type: str = Field(..., max_length=50)
    source_name: str = Field(..., max_length=255)
    source_role: Optional[str] = Field(None, max_length=100)
    quote: str
    rating: Optional[int] = Field(None, ge=1, le=5)
    avatar_id: Optional[UUID] = None
    is_featured: bool = False


class PublicTestimonialCreate(PublicTestimonialBase):
    pass


class PublicTestimonialUpdate(BaseModel):
    source_type: Optional[str] = Field(None, max_length=50)
    source_name: Optional[str] = Field(None, max_length=255)
    source_role: Optional[str] = Field(None, max_length=100)
    quote: Optional[str] = None
    rating: Optional[int] = Field(None, ge=1, le=5)
    avatar_id: Optional[UUID] = None
    is_featured: Optional[bool] = None
    status: Optional[PublicContentStatus] = None


class PublicTestimonialResponse(PublicTestimonialBase, _ResponseMixin):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# News schemas
# ---------------------------------------------------------------------------


class PublicNewsBase(_StatusMixin):
    slug: str = Field(..., max_length=255)
    title: str = Field(..., max_length=255)
    summary: Optional[str] = None
    body: str
    reading_time_minutes: Optional[int] = Field(None, ge=0)
    cover_image_id: Optional[UUID] = None
    tags: list[str] = Field(default_factory=list)


class PublicNewsCreate(PublicNewsBase):
    pass


class PublicNewsUpdate(BaseModel):
    slug: Optional[str] = Field(None, max_length=255)
    title: Optional[str] = Field(None, max_length=255)
    summary: Optional[str] = None
    body: Optional[str] = None
    reading_time_minutes: Optional[int] = Field(None, ge=0)
    cover_image_id: Optional[UUID] = None
    tags: Optional[list[str]] = None
    status: Optional[PublicContentStatus] = None


class PublicNewsResponse(PublicNewsBase, _ResponseMixin):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Event content schemas
# ---------------------------------------------------------------------------


class PublicEventContentBase(_StatusMixin):
    recital_id: Optional[UUID] = None
    title: str = Field(..., max_length=255)
    slug: str = Field(..., max_length=255)
    description: str
    start_at: datetime
    end_at: Optional[datetime] = None
    location: Optional[str] = Field(None, max_length=255)
    registration_url: Optional[str] = Field(None, max_length=500)
    ticket_price: Optional[Decimal] = Field(None, max_digits=10, decimal_places=2, ge=0)


class PublicEventContentCreate(PublicEventContentBase):
    pass


class PublicEventContentUpdate(BaseModel):
    recital_id: Optional[UUID] = None
    title: Optional[str] = Field(None, max_length=255)
    slug: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    start_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    location: Optional[str] = Field(None, max_length=255)
    registration_url: Optional[str] = Field(None, max_length=500)
    ticket_price: Optional[Decimal] = Field(None, max_digits=10, decimal_places=2, ge=0)
    status: Optional[PublicContentStatus] = None


class PublicEventContentResponse(PublicEventContentBase, _ResponseMixin):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Library item schemas
# ---------------------------------------------------------------------------


class PublicLibraryItemBase(_StatusMixin):
    material_id: Optional[UUID] = None
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    category: Optional[str] = Field(None, max_length=100)
    download_url: Optional[str] = Field(None, max_length=500)
    preview_image_id: Optional[UUID] = None


class PublicLibraryItemCreate(PublicLibraryItemBase):
    pass


class PublicLibraryItemUpdate(BaseModel):
    material_id: Optional[UUID] = None
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = Field(None, max_length=100)
    download_url: Optional[str] = Field(None, max_length=500)
    preview_image_id: Optional[UUID] = None
    status: Optional[PublicContentStatus] = None


class PublicLibraryItemResponse(PublicLibraryItemBase, _ResponseMixin):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Version schemas
# ---------------------------------------------------------------------------


class PublicContentVersionResponse(BaseModel):
    """Snapshot information for audits and rollbacks."""

    id: UUID
    content_type: PublicContentType
    content_id: UUID
    payload: dict
    change_type: PublicContentChangeType
    status: PublicContentStatus
    school_id: Optional[UUID] = None
    changed_by_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Version rollback request schema
# ---------------------------------------------------------------------------


class PublicContentRollbackRequest(BaseModel):
    """Schema for rollback requests."""

    version_id: UUID


__all__ = [
    "PublicBannerCreate",
    "PublicBannerUpdate",
    "PublicBannerResponse",
    "PublicCourseHighlightCreate",
    "PublicCourseHighlightUpdate",
    "PublicCourseHighlightResponse",
    "PublicTestimonialCreate",
    "PublicTestimonialUpdate",
    "PublicTestimonialResponse",
    "PublicNewsCreate",
    "PublicNewsUpdate",
    "PublicNewsResponse",
    "PublicEventContentCreate",
    "PublicEventContentUpdate",
    "PublicEventContentResponse",
    "PublicLibraryItemCreate",
    "PublicLibraryItemUpdate",
    "PublicLibraryItemResponse",
    "PublicContentVersionResponse",
    "PublicContentRollbackRequest",
]
