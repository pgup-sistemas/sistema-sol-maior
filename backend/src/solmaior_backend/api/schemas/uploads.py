"""Pydantic schemas for file upload resources."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FileUploadResponse(BaseModel):
    id: UUID
    school_id: UUID
    uploaded_by_id: UUID
    original_filename: str
    stored_filename: str
    file_path: str
    file_url: str
    file_type: str
    file_size_bytes: int
    mime_type: Optional[str] = None
    entity_type: Optional[str] = None
    entity_id: Optional[UUID] = None
    virus_scan_status: str
    virus_scan_at: Optional[datetime] = None
    is_public: bool
    download_count: int
    created_at: datetime
    expires_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
