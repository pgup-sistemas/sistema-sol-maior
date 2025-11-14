"""File Management module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


class FileType(str, Enum):
    """File type categories."""
    DOCUMENT = "document"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    ARCHIVE = "archive"
    SPREADSHEET = "spreadsheet"
    PRESENTATION = "presentation"
    PDF = "pdf"
    OTHER = "other"


class MaterialType(str, Enum):
    """Material types for educational content."""
    LESSON_MATERIAL = "lesson_material"
    HOMEWORK = "homework"
    REFERENCE = "reference"
    TEMPLATE = "template"
    EXAM = "exam"
    CERTIFICATE = "certificate"
    RESOURCE = "resource"
    MULTIMEDIA = "multimedia"


class StorageProvider(str, Enum):
    """Storage providers."""
    LOCAL = "local"
    AWS_S3 = "aws_s3"
    GOOGLE_CLOUD = "google_cloud"
    AZURE_BLOB = "azure_blob"
    DIGITAL_OCEAN = "digital_ocean"


class AccessLevel(str, Enum):
    """File access levels."""
    PUBLIC = "public"
    SCHOOL = "school"
    TEACHER = "teacher"
    STUDENT = "student"
    GUARDIAN = "guardian"
    PRIVATE = "private"


class ProcessingStatus(str, Enum):
    """File processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    THUMBNAIL_GENERATED = "thumbnail_generated"
    VIRUS_SCANNED = "virus_scanned"


# File Upload Schemas
class FileUploadRequest(BaseModel):
    """File upload request schema."""
    filename: str = Field(..., min_length=1, max_length=255)
    content_type: str = Field(..., min_length=1, max_length=100)
    file_size: int = Field(..., ge=0)
    file_type: FileType
    category: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = Field(default_factory=list)
    access_level: AccessLevel = AccessLevel.PRIVATE
    is_public: bool = False
    expires_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


class FileUploadResponse(BaseModel):
    """File upload response schema."""
    id: uuid.UUID
    school_id: uuid.UUID
    filename: str
    original_filename: str
    content_type: str
    file_size: int
    file_type: FileType
    category: Optional[str]
    description: Optional[str]
    tags: List[str]
    access_level: AccessLevel
    is_public: bool
    file_path: str
    file_url: str
    thumbnail_url: Optional[str]
    checksum: str
    storage_provider: StorageProvider
    processing_status: ProcessingStatus
    uploaded_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime]
    download_count: int = 0
    metadata: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True


# Material Management Schemas
class MaterialBase(BaseModel):
    """Base material schema."""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    material_type: MaterialType
    subject: Optional[str] = Field(None, max_length=100)
    grade_level: Optional[str] = Field(None, max_length=50)
    difficulty_level: Optional[str] = Field(None, max_length=50)
    estimated_time: Optional[int] = Field(None, ge=1)  # minutes
    tags: Optional[List[str]] = Field(default_factory=list)
    is_public: bool = False
    is_downloadable: bool = True
    requires_approval: bool = False
    metadata: Optional[Dict[str, Any]] = None


class MaterialCreate(MaterialBase):
    """Schema for creating materials."""
    file_ids: List[uuid.UUID]
    course_id: Optional[uuid.UUID] = None
    lesson_id: Optional[uuid.UUID] = None


class MaterialUpdate(BaseModel):
    """Schema for updating materials."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1, max_length=1000)
    material_type: Optional[MaterialType] = None
    subject: Optional[str] = Field(None, max_length=100)
    grade_level: Optional[str] = Field(None, max_length=50)
    difficulty_level: Optional[str] = Field(None, max_length=50)
    estimated_time: Optional[int] = Field(None, ge=1)
    tags: Optional[List[str]] = None
    is_public: Optional[bool] = None
    is_downloadable: Optional[bool] = None
    requires_approval: Optional[bool] = None
    file_ids: Optional[List[uuid.UUID]] = None
    course_id: Optional[uuid.UUID] = None
    lesson_id: Optional[uuid.UUID] = None
    metadata: Optional[Dict[str, Any]] = None


class MaterialResponse(MaterialBase):
    """Schema for material response."""
    id: uuid.UUID
    school_id: uuid.UUID
    file_ids: List[uuid.UUID]
    course_id: Optional[uuid.UUID]
    lesson_id: Optional[uuid.UUID]
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    approved_at: Optional[datetime]
    approved_by: Optional[uuid.UUID]
    view_count: int = 0
    download_count: int = 0
    rating: Optional[Decimal] = None
    rating_count: int = 0
    files: List[FileUploadResponse]

    class Config:
        from_attributes = True


# File Access and Permission Schemas
class FileShareRequest(BaseModel):
    """File sharing request."""
    file_id: uuid.UUID
    share_with: List[uuid.UUID]  # User IDs
    access_level: AccessLevel
    expires_at: Optional[datetime] = None
    allow_download: bool = True
    allow_preview: bool = True
    message: Optional[str] = Field(None, max_length=500)


class FileShareResponse(BaseModel):
    """File share response."""
    id: uuid.UUID
    file_id: uuid.UUID
    shared_by: uuid.UUID
    shared_with: List[uuid.UUID]
    access_level: AccessLevel
    expires_at: Optional[datetime]
    allow_download: bool
    allow_preview: bool
    message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class FilePermission(BaseModel):
    """File permission schema."""
    user_id: uuid.UUID
    can_view: bool = True
    can_download: bool = False
    can_edit: bool = False
    can_delete: bool = False
    can_share: bool = False
    expires_at: Optional[datetime] = None


# Folder Management Schemas
class FolderBase(BaseModel):
    """Base folder schema."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    parent_id: Optional[uuid.UUID] = None
    is_public: bool = False
    access_level: AccessLevel = AccessLevel.PRIVATE
    color: Optional[str] = Field(None, max_length=7)  # Hex color
    metadata: Optional[Dict[str, Any]] = None


class FolderCreate(FolderBase):
    """Schema for creating folders."""
    pass


class FolderUpdate(BaseModel):
    """Schema for updating folders."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    parent_id: Optional[uuid.UUID] = None
    is_public: Optional[bool] = None
    access_level: Optional[AccessLevel] = None
    color: Optional[str] = Field(None, max_length=7)
    metadata: Optional[Dict[str, Any]] = None


class FolderResponse(FolderBase):
    """Schema for folder response."""
    id: uuid.UUID
    school_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    file_count: int = 0
    folder_count: int = 0
    total_size: int = 0
    path: str  # Full path from root

    class Config:
        from_attributes = True


# File Versioning Schemas
class FileVersion(BaseModel):
    """File version schema."""
    id: uuid.UUID
    file_id: uuid.UUID
    version_number: int
    filename: str
    file_size: int
    checksum: str
    file_path: str
    created_by: uuid.UUID
    created_at: datetime
    is_current: bool = False
    change_description: Optional[str] = Field(None, max_length=500)

    class Config:
        from_attributes = True


class FileVersionCreate(BaseModel):
    """Schema for creating file versions."""
    change_description: Optional[str] = Field(None, max_length=500)


# Search and Filter Schemas
class FileSearchRequest(BaseModel):
    """File search request."""
    query: Optional[str] = Field(None, max_length=200)
    file_type: Optional[FileType] = None
    content_type: Optional[str] = None
    category: Optional[str] = None
    access_level: Optional[AccessLevel] = None
    uploaded_by: Optional[uuid.UUID] = None
    tags: Optional[List[str]] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    size_min: Optional[int] = None
    size_max: Optional[int] = None
    folder_id: Optional[uuid.UUID] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class MaterialSearchRequest(BaseModel):
    """Material search request."""
    query: Optional[str] = Field(None, max_length=200)
    material_type: Optional[MaterialType] = None
    subject: Optional[str] = None
    grade_level: Optional[str] = None
    difficulty_level: Optional[str] = None
    course_id: Optional[uuid.UUID] = None
    lesson_id: Optional[uuid.UUID] = None
    created_by: Optional[uuid.UUID] = None
    tags: Optional[List[str]] = None
    is_public: Optional[bool] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class FolderSearchRequest(BaseModel):
    """Folder search request."""
    query: Optional[str] = Field(None, max_length=200)
    parent_id: Optional[uuid.UUID] = None
    access_level: Optional[AccessLevel] = None
    created_by: Optional[uuid.UUID] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


# Bulk Operations Schemas
class BulkFileUpload(BaseModel):
    """Bulk file upload request."""
    files: List[FileUploadRequest]
    folder_id: Optional[uuid.UUID] = None
    create_folder: bool = False
    folder_name: Optional[str] = None


class BulkFileOperation(BaseModel):
    """Bulk file operation request."""
    file_ids: List[uuid.UUID]
    operation: str  # delete, move, copy, share
    target_folder_id: Optional[uuid.UUID] = None
    operation_params: Optional[Dict[str, Any]] = None


# Statistics and Analytics Schemas
class FileStats(BaseModel):
    """File statistics."""
    total_files: int
    total_size: int
    by_type: Dict[str, int]
    by_category: Dict[str, int]
    by_access_level: Dict[str, int]
    upload_trend: Dict[str, int]  # date -> count
    storage_usage: Dict[str, int]  # provider -> size


class MaterialStats(BaseModel):
    """Material statistics."""
    total_materials: int
    by_type: Dict[str, int]
    by_subject: Dict[str, int]
    by_grade_level: Dict[str, int]
    public_materials: int
    private_materials: int
    download_stats: Dict[str, int]  # material_id -> downloads
    rating_stats: Dict[str, Decimal]  # material_id -> average_rating


class StorageUsage(BaseModel):
    """Storage usage statistics."""
    total_storage: int
    used_storage: int
    available_storage: int
    usage_percentage: Decimal
    by_provider: Dict[str, Dict[str, int]]  # provider -> {used, available}
    by_file_type: Dict[str, int]
    growth_trend: Dict[str, int]  # month -> storage_used


# Preview and Thumbnail Schemas
class FilePreview(BaseModel):
    """File preview information."""
    file_id: uuid.UUID
    preview_type: str  # image, text, pdf, video
    preview_url: str
    thumbnail_url: Optional[str]
    preview_size: Dict[str, int]  # width, height
    preview_generated_at: datetime
    expires_at: Optional[datetime]


class ThumbnailRequest(BaseModel):
    """Thumbnail generation request."""
    file_id: uuid.UUID
    width: int = Field(200, ge=50, le=1000)
    height: int = Field(200, ge=50, le=1000)
    quality: int = Field(80, ge=1, le=100)


# Virus Scan and Security Schemas
class VirusScanResult(BaseModel):
    """Virus scan result."""
    file_id: uuid.UUID
    scan_status: str  # clean, infected, error
    scan_engine: str
    scan_time: datetime
    threats_found: List[str]
    quarantine_status: bool = False


class FileSecurity(BaseModel):
    """File security information."""
    file_id: uuid.UUID
    is_encrypted: bool = False
    encryption_algorithm: Optional[str] = None
    has_watermark: bool = False
    access_log_enabled: bool = True
    download_limit: Optional[int] = None
    ip_restrictions: Optional[List[str]] = None


# Integration Schemas
class CloudStorageConfig(BaseModel):
    """Cloud storage configuration."""
    provider: StorageProvider
    credentials: Dict[str, str]  # Provider-specific credentials
    bucket_name: str
    region: Optional[str] = None
    custom_domain: Optional[str] = None
    cdn_enabled: bool = False


class BackupConfig(BaseModel):
    """Backup configuration."""
    backup_enabled: bool = True
    backup_frequency: str  # daily, weekly, monthly
    retention_days: int = Field(30, ge=1, le=365)
    backup_location: str
    compression_enabled: bool = True
    encryption_enabled: bool = True


# Activity Log Schemas
class FileActivity(BaseModel):
    """File activity log."""
    id: uuid.UUID
    file_id: uuid.UUID
    user_id: uuid.UUID
    action: str  # upload, download, view, edit, delete, share
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    timestamp: datetime
    details: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class MaterialActivity(BaseModel):
    """Material activity log."""
    id: uuid.UUID
    material_id: uuid.UUID
    user_id: uuid.UUID
    action: str  # create, view, download, rate, comment
    timestamp: datetime
    details: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


# Rating and Review Schemas
class MaterialRating(BaseModel):
    """Material rating schema."""
    material_id: uuid.UUID
    user_id: uuid.UUID
    rating: int = Field(..., ge=1, le=5)
    review: Optional[str] = Field(None, max_length=1000)
    created_at: datetime


class MaterialReview(BaseModel):
    """Material review schema."""
    id: uuid.UUID
    material_id: uuid.UUID
    user_id: uuid.UUID
    rating: int
    review: Optional[str]
    is_public: bool = True
    helpful_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Workflow and Approval Schemas
class MaterialApproval(BaseModel):
    """Material approval workflow."""
    id: uuid.UUID
    material_id: uuid.UUID
    submitted_by: uuid.UUID
    reviewed_by: Optional[uuid.UUID] = None
    status: str  # pending, approved, rejected
    review_notes: Optional[str] = Field(None, max_length=1000)
    submitted_at: datetime
    reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ApprovalRequest(BaseModel):
    """Approval request schema."""
    material_id: uuid.UUID
    reviewer_id: uuid.UUID
    message: Optional[str] = Field(None, max_length=500)
    priority: str = "normal"  # low, normal, high, urgent


# Template Schemas
class FileTemplate(BaseModel):
    """File template schema."""
    id: uuid.UUID
    name: str
    description: str
    template_file_id: uuid.UUID
    category: str
    variables: List[str]  # Template variables
    is_public: bool = False
    created_by: uuid.UUID
    created_at: datetime
    usage_count: int = 0

    class Config:
        from_attributes = True


class TemplateCreate(BaseModel):
    """Schema for creating file templates."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=500)
    template_file_id: uuid.UUID
    category: str = Field(..., max_length=50)
    variables: List[str] = Field(default_factory=list)
    is_public: bool = False
