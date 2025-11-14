"""Pydantic schemas for EducationalMaterial, MaterialPurchase, and PublicResource models."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ===== EDUCATIONAL MATERIAL SCHEMAS =====


class EducationalMaterialBase(BaseModel):
    """Base schema for EducationalMaterial."""
    
    title: str = Field(..., max_length=255, description="Material title")
    description: Optional[str] = Field(None, description="Material description")
    category: Literal["sheet_music", "exercise", "theory", "video", "audio", "other"] = Field(
        default="sheet_music",
        description="Material category"
    )
    file_url: str = Field(..., max_length=500, description="File URL")
    file_type: Optional[str] = Field(None, max_length=50, description="File MIME type")
    thumbnail_url: Optional[str] = Field(None, max_length=500, description="Thumbnail URL")
    price: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
        description="Price (0 for free)"
    )
    is_paid: bool = Field(default=False, description="Whether material requires payment")
    visible_to_public: bool = Field(default=False, description="Visible to non-enrolled users")
    visible_to_students: bool = Field(default=True, description="Visible to enrolled students")
    course_id: Optional[UUID] = Field(None, description="Associated course ID")
    tags: list[str] = Field(default_factory=list, description="Tags for categorization")
    is_active: bool = Field(default=True, description="Whether material is active")


class EducationalMaterialCreate(EducationalMaterialBase):
    """Schema for creating an EducationalMaterial."""
    
    file_size_bytes: Optional[int] = Field(None, gt=0, description="File size in bytes")


class EducationalMaterialUpdate(BaseModel):
    """Schema for updating an EducationalMaterial."""
    
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    category: Optional[Literal["sheet_music", "exercise", "theory", "video", "audio", "other"]] = None
    thumbnail_url: Optional[str] = Field(None, max_length=500)
    price: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=2)
    is_paid: Optional[bool] = None
    visible_to_public: Optional[bool] = None
    visible_to_students: Optional[bool] = None
    course_id: Optional[UUID] = None
    tags: Optional[list[str]] = None
    is_active: Optional[bool] = None


class EducationalMaterialResponse(EducationalMaterialBase):
    """Schema for EducationalMaterial response."""
    
    id: UUID
    school_id: UUID
    file_size_bytes: Optional[int] = None
    download_count: int = 0
    uploaded_by_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EducationalMaterialWithDetails(EducationalMaterialResponse):
    """Schema for EducationalMaterial with details."""
    
    uploaded_by_name: str
    course_name: Optional[str] = None
    has_purchased: bool = False  # For current user
    can_download: bool = False  # For current user


class EducationalMaterialListResponse(BaseModel):
    """Schema for paginated EducationalMaterial list."""
    
    items: list[EducationalMaterialResponse]
    total: int
    page: int
    per_page: int
    pages: int


# ===== MATERIAL PURCHASE SCHEMAS =====


class MaterialPurchaseBase(BaseModel):
    """Base schema for MaterialPurchase."""
    
    material_id: UUID = Field(..., description="Material ID")
    student_id: UUID = Field(..., description="Student ID")
    amount: Decimal = Field(..., ge=0, max_digits=10, decimal_places=2, description="Purchase amount")


class MaterialPurchaseCreate(MaterialPurchaseBase):
    """Schema for creating a MaterialPurchase."""
    
    payment_method: Literal["credit_card", "boleto", "pix", "cash"] = Field(
        ...,
        description="Payment method"
    )


class MaterialPurchaseResponse(MaterialPurchaseBase):
    """Schema for MaterialPurchase response."""
    
    id: UUID
    payment_id: UUID
    purchased_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaterialPurchaseWithDetails(MaterialPurchaseResponse):
    """Schema for MaterialPurchase with details."""
    
    material_title: str
    student_name: str
    payment_status: str


class MaterialPurchaseListResponse(BaseModel):
    """Schema for paginated MaterialPurchase list."""
    
    items: list[MaterialPurchaseResponse]
    total: int
    page: int
    per_page: int
    pages: int


# ===== PUBLIC RESOURCE SCHEMAS =====


class PublicResourceBase(BaseModel):
    """Base schema for PublicResource."""
    
    title: str = Field(..., max_length=255, description="Resource title")
    description: Optional[str] = Field(None, description="Resource description")
    resource_type: Literal["pdf", "video", "audio", "link", "article"] = Field(
        ...,
        description="Resource type"
    )
    file_url: Optional[str] = Field(None, max_length=500, description="File URL")
    external_url: Optional[str] = Field(None, max_length=500, description="External URL")
    thumbnail_url: Optional[str] = Field(None, max_length=500, description="Thumbnail URL")
    tags: list[str] = Field(default_factory=list, description="Tags")
    published: bool = Field(default=True, description="Whether resource is published")


class PublicResourceCreate(PublicResourceBase):
    """Schema for creating a PublicResource."""
    pass


class PublicResourceUpdate(BaseModel):
    """Schema for updating a PublicResource."""
    
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    resource_type: Optional[Literal["pdf", "video", "audio", "link", "article"]] = None
    file_url: Optional[str] = Field(None, max_length=500)
    external_url: Optional[str] = Field(None, max_length=500)
    thumbnail_url: Optional[str] = Field(None, max_length=500)
    tags: Optional[list[str]] = None
    published: Optional[bool] = None


class PublicResourceResponse(PublicResourceBase):
    """Schema for PublicResource response."""
    
    id: UUID
    school_id: UUID
    views_count: int = 0
    uploaded_by_id: UUID
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PublicResourceWithDetails(PublicResourceResponse):
    """Schema for PublicResource with details."""
    
    uploaded_by_name: str


class PublicResourceListResponse(BaseModel):
    """Schema for paginated PublicResource list."""
    
    items: list[PublicResourceResponse]
    total: int
    page: int
    per_page: int
    pages: int


# ===== STATS SCHEMAS =====


class MaterialStats(BaseModel):
    """Schema for material statistics."""
    
    total_materials: int
    free_count: int
    paid_count: int
    public_count: int
    total_downloads: int
    total_purchases: int
    total_revenue: Decimal = Decimal("0.00")
    by_category: dict[str, int] = Field(default_factory=dict)
    by_course: dict[str, int] = Field(default_factory=dict)
    most_downloaded: list[dict] = Field(default_factory=list)
    most_purchased: list[dict] = Field(default_factory=list)


class DownloadRequest(BaseModel):
    """Schema for material download request."""
    
    student_id: UUID = Field(..., description="Student requesting download")
    track_analytics: bool = Field(default=True, description="Track download in analytics")
