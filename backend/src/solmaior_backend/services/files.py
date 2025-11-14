"""File Management service classes following SolMaior SPEC."""

from __future__ import annotations

import uuid
import hashlib
import os
import mimetypes
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Tuple, Any, BinaryIO
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_, desc, asc

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.files import (
    FileUploadRequest, FileUploadResponse, FileSearchRequest,
    MaterialCreate, MaterialUpdate, MaterialSearchRequest, MaterialResponse,
    FolderCreate, FolderUpdate, FolderSearchRequest, FolderResponse,
    FileShareRequest, FileShareResponse, FileVersionCreate,
    BulkFileUpload, BulkFileOperation, FileStats, MaterialStats,
    StorageUsage, FilePreview, ThumbnailRequest, VirusScanResult,
    FileSecurity, MaterialRating, MaterialReview, MaterialApproval,
    ApprovalRequest, FileTemplate, TemplateCreate, FileActivity,
    MaterialActivity, FileType, MaterialType, StorageProvider,
    AccessLevel, ProcessingStatus
)


class FileUploadService:
    """Service for file upload and management operations."""

    def __init__(self, db: Session):
        self.db = db
        self.upload_path = "/tmp/uploads"  # Configure based on environment
        self.max_file_size = 100 * 1024 * 1024  # 100MB default

    def upload_file(self, file_request: FileUploadRequest, file_content: bytes,
                   school_id: uuid.UUID, uploaded_by: uuid.UUID) -> dict:
        """Upload a file to storage."""
        from solmaior_backend.db.models.core import File

        # Validate file size
        if file_request.file_size > self.max_file_size:
            raise ValueError(f"File size exceeds maximum allowed size of {self.max_file_size} bytes")

        # Generate file path and checksum
        file_id = uuid.uuid4()
        checksum = hashlib.sha256(file_content).hexdigest()
        file_extension = os.path.splitext(file_request.filename)[1]
        stored_filename = f"{file_id}{file_extension}"
        file_path = os.path.join(self.upload_path, stored_filename)

        # Ensure upload directory exists
        os.makedirs(self.upload_path, exist_ok=True)

        # Save file to storage
        with open(file_path, 'wb') as f:
            f.write(file_content)

        # Create file record
        file_record = File(
            id=file_id,
            school_id=school_id,
            uploaded_by=uploaded_by,
            filename=stored_filename,
            original_filename=file_request.filename,
            content_type=file_request.content_type,
            file_size=file_request.file_size,
            file_type=file_request.file_type,
            category=file_request.category,
            description=file_request.description,
            tags=file_request.tags or [],
            access_level=file_request.access_level,
            is_public=file_request.is_public,
            file_path=file_path,
            checksum=checksum,
            storage_provider=StorageProvider.LOCAL,
            processing_status=ProcessingStatus.PENDING,
            expires_at=file_request.expires_at,
            metadata=file_request.metadata or {}
        )

        self.db.add(file_record)
        self.db.commit()
        self.db.refresh(file_record)

        # Start background processing
        self._process_file(file_record.id)

        return file_record

    def get_file_by_id(self, file_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get file by ID with tenant validation."""
        from solmaior_backend.db.models.core import File

        file_record = self.db.execute(
            select(File).where(
                and_(File.id == file_id, File.school_id == school_id)
            )
        ).scalar_one_or_none()

        return file_record

    def update_file(self, file_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update file information."""
        from solmaior_backend.db.models.core import File

        file_record = self.db.execute(
            select(File).where(File.id == file_id)
        ).scalar_one_or_none()

        if not file_record:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(file_record, field):
                setattr(file_record, field, value)

        self.db.commit()
        self.db.refresh(file_record)

        return file_record

    def delete_file(self, file_id: uuid.UUID, school_id: uuid.UUID) -> bool:
        """Delete a file."""
        from solmaior_backend.db.models.core import File

        file_record = self.db.execute(
            select(File).where(
                and_(File.id == file_id, File.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not file_record:
            return False

        # Delete physical file
        try:
            if os.path.exists(file_record.file_path):
                os.remove(file_record.file_path)
        except Exception:
            pass  # Ignore physical file deletion errors

        # Delete database record
        self.db.delete(file_record)
        self.db.commit()

        # Log activity
        self._log_file_activity(file_id, 'delete', None)

        return True

    def search_files(self, search_request: FileSearchRequest,
                     school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search files with advanced filters."""
        from solmaior_backend.db.models.core import File

        query = select(File).where(File.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    File.filename.ilike(search_term),
                    File.original_filename.ilike(search_term),
                    File.description.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.file_type:
            query = query.where(File.file_type == search_request.file_type)
        if search_request.content_type:
            query = query.where(File.content_type.like(f"{search_request.content_type}%"))
        if search_request.category:
            query = query.where(File.category == search_request.category)
        if search_request.access_level:
            query = query.where(File.access_level == search_request.access_level)
        if search_request.uploaded_by:
            query = query.where(File.uploaded_by == search_request.uploaded_by)
        if search_request.size_min:
            query = query.where(File.file_size >= search_request.size_min)
        if search_request.size_max:
            query = query.where(File.file_size <= search_request.size_max)
        if search_request.folder_id:
            query = query.where(File.folder_id == search_request.folder_id)
        if search_request.date_from:
            query = query.where(File.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(File.created_at <= search_request.date_to)

        # Filter by tags if provided
        if search_request.tags:
            for tag in search_request.tags:
                query = query.where(File.tags.contains([tag]))

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(File.created_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        files = self.db.execute(query).scalars().all()

        return files, total

    def download_file(self, file_id: uuid.UUID, school_id: uuid.UUID, user_id: uuid.UUID) -> Optional[str]:
        """Get file download URL and increment download count."""
        from solmaior_backend.db.models.core import File

        file_record = self.db.execute(
            select(File).where(
                and_(File.id == file_id, File.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not file_record:
            return None

        # Check access permissions
        if not self._check_file_access(file_record, user_id):
            raise ValueError("Access denied")

        # Increment download count
        file_record.download_count += 1
        self.db.commit()

        # Log activity
        self._log_file_activity(file_id, 'download', user_id)

        # Return file path (in real implementation, return signed URL)
        return file_record.file_path

    def share_file(self, share_request: FileShareRequest, school_id: uuid.UUID,
                   shared_by: uuid.UUID) -> dict:
        """Share a file with users."""
        from solmaior_backend.db.models.core import File, FileShare

        # Validate file exists and user has permission
        file_record = self.db.execute(
            select(File).where(
                and_(File.id == share_request.file_id, File.school_id == school_id)
            )
        ).scalar_one_or_none()

        if not file_record:
            raise ValueError("File not found")

        if not self._check_file_access(file_record, shared_by):
            raise ValueError("Access denied")

        # Create share record
        share_record = FileShare(
            id=uuid.uuid4(),
            file_id=share_request.file_id,
            shared_by=shared_by,
            shared_with=share_request.share_with,
            access_level=share_request.access_level,
            expires_at=share_request.expires_at,
            allow_download=share_request.allow_download,
            allow_preview=share_request.allow_preview,
            message=share_request.message
        )

        self.db.add(share_record)
        self.db.commit()
        self.db.refresh(share_record)

        # Log activity
        self._log_file_activity(share_request.file_id, 'share', shared_by)

        return share_record

    def get_file_stats(self, school_id: uuid.UUID) -> FileStats:
        """Get file statistics for a school."""
        from solmaior_backend.db.models.core import File

        # Total files and size
        total_files = self.db.execute(
            select(func.count(File.id)).where(File.school_id == school_id)
        ).scalar()

        total_size = self.db.execute(
            select(func.sum(File.file_size)).where(File.school_id == school_id)
        ).scalar() or 0

        # By type
        by_type = dict(self.db.execute(
            select(File.file_type, func.count(File.id))
            .where(File.school_id == school_id)
            .group_by(File.file_type)
        ).all())

        # By category
        by_category = dict(self.db.execute(
            select(File.category, func.count(File.id))
            .where(and_(File.school_id == school_id, File.category.isnot(None)))
            .group_by(File.category)
        ).all())

        # By access level
        by_access_level = dict(self.db.execute(
            select(File.access_level, func.count(File.id))
            .where(File.school_id == school_id)
            .group_by(File.access_level)
        ).all())

        # Upload trend (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        upload_trend = dict(self.db.execute(
            select(
                func.date(File.created_at).label('date'),
                func.count(File.id).label('count')
            )
            .where(and_(File.school_id == school_id, File.created_at >= thirty_days_ago))
            .group_by(func.date(File.created_at))
            .order_by('date')
        ).all())

        # Storage usage by provider
        storage_usage = dict(self.db.execute(
            select(File.storage_provider, func.sum(File.file_size))
            .where(File.school_id == school_id)
            .group_by(File.storage_provider)
        ).all())

        return FileStats(
            total_files=total_files,
            total_size=total_size,
            by_type=by_type,
            by_category=by_category,
            by_access_level=by_access_level,
            upload_trend=upload_trend,
            storage_usage=storage_usage
        )

    def _process_file(self, file_id: uuid.UUID) -> None:
        """Process uploaded file (generate thumbnails, scan for viruses, etc.)."""
        # In real implementation, this would be a background task
        try:
            # Update status to processing
            self.update_file(file_id, {'processing_status': ProcessingStatus.PROCESSING})

            # Generate thumbnail for images
            file_record = self.get_file_by_id(file_id, self.db.execute(select(func.current_setting('app.current_school_id'))).scalar() or uuid.uuid4())
            
            if file_record and file_record.file_type == FileType.IMAGE:
                thumbnail_path = self._generate_thumbnail(file_record.file_path)
                if thumbnail_path:
                    self.update_file(file_id, {
                        'thumbnail_path': thumbnail_path,
                        'processing_status': ProcessingStatus.THUMBNAIL_GENERATED
                    })

            # Scan for viruses
            scan_result = self._scan_for_viruses(file_record.file_path)
            if scan_result['clean']:
                self.update_file(file_id, {'processing_status': ProcessingStatus.VIRUS_SCANNED})
            else:
                self.update_file(file_id, {
                    'processing_status': ProcessingStatus.FAILED,
                    'error_message': 'Virus detected'
                })

            # Final status
            self.update_file(file_id, {'processing_status': ProcessingStatus.COMPLETED})

        except Exception as e:
            self.update_file(file_id, {
                'processing_status': ProcessingStatus.FAILED,
                'error_message': str(e)
            })

    def _generate_thumbnail(self, file_path: str) -> Optional[str]:
        """Generate thumbnail for image files."""
        # Implementation would use PIL or similar library
        thumbnail_path = file_path.replace('.', '_thumb.')
        # Placeholder implementation
        return thumbnail_path

    def _scan_for_viruses(self, file_path: str) -> Dict[str, Any]:
        """Scan file for viruses."""
        # Implementation would integrate with antivirus software
        return {'clean': True, 'threats': []}

    def _check_file_access(self, file_record, user_id: uuid.UUID) -> bool:
        """Check if user has access to file."""
        # Implementation would check user permissions
        return True

    def _log_file_activity(self, file_id: uuid.UUID, action: str, user_id: Optional[uuid.UUID]) -> None:
        """Log file activity."""
        from solmaior_backend.db.models.core import FileActivity

        activity = FileActivity(
            id=uuid.uuid4(),
            file_id=file_id,
            user_id=user_id,
            action=action,
            timestamp=datetime.utcnow()
        )

        self.db.add(activity)
        self.db.commit()


class MaterialService:
    """Service for educational material management."""

    def __init__(self, db: Session):
        self.db = db

    def create_material(self, material_data: MaterialCreate, school_id: uuid.UUID,
                       created_by: uuid.UUID) -> dict:
        """Create a new educational material."""
        from solmaior_backend.db.models.core import Material, File

        # Validate files exist
        files = self.db.execute(
            select(File).where(
                and_(
                    File.id.in_(material_data.file_ids),
                    File.school_id == school_id
                )
            )
        ).scalars().all()

        if len(files) != len(material_data.file_ids):
            raise ValueError("One or more files not found")

        # Create material
        material = Material(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            **material_data.dict()
        )

        self.db.add(material)
        self.db.commit()
        self.db.refresh(material)

        # Log activity
        self._log_material_activity(material.id, 'create', created_by)

        return material

    def update_material(self, material_id: uuid.UUID, update_data: dict,
                       user_id: uuid.UUID) -> Optional[dict]:
        """Update material information."""
        from solmaior_backend.db.models.core import Material

        material = self.db.execute(
            select(Material).where(Material.id == material_id)
        ).scalar_one_or_none()

        if not material:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(material, field):
                setattr(material, field, value)

        self.db.commit()
        self.db.refresh(material)

        # Log activity
        self._log_material_activity(material_id, 'update', user_id)

        return material

    def get_material_by_id(self, material_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get material by ID with tenant validation."""
        from solmaior_backend.db.models.core import Material

        material = self.db.execute(
            select(Material).where(
                and_(Material.id == material_id, Material.school_id == school_id)
            )
        ).scalar_one_or_none()

        return material

    def search_materials(self, search_request: MaterialSearchRequest,
                         school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search materials with advanced filters."""
        from solmaior_backend.db.models.core import Material

        query = select(Material).where(Material.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    Material.title.ilike(search_term),
                    Material.description.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.material_type:
            query = query.where(Material.material_type == search_request.material_type)
        if search_request.subject:
            query = query.where(Material.subject == search_request.subject)
        if search_request.grade_level:
            query = query.where(Material.grade_level == search_request.grade_level)
        if search_request.difficulty_level:
            query = query.where(Material.difficulty_level == search_request.difficulty_level)
        if search_request.course_id:
            query = query.where(Material.course_id == search_request.course_id)
        if search_request.lesson_id:
            query = query.where(Material.lesson_id == search_request.lesson_id)
        if search_request.created_by:
            query = query.where(Material.created_by == search_request.created_by)
        if search_request.is_public is not None:
            query = query.where(Material.is_public == search_request.is_public)
        if search_request.date_from:
            query = query.where(Material.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Material.created_at <= search_request.date_to)

        # Filter by tags if provided
        if search_request.tags:
            for tag in search_request.tags:
                query = query.where(Material.tags.contains([tag]))

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Material.created_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        materials = self.db.execute(query).scalars().all()

        return materials, total

    def rate_material(self, material_id: uuid.UUID, user_id: uuid.UUID,
                      rating: int, review: Optional[str] = None) -> dict:
        """Rate a material."""
        from solmaior_backend.db.models.core import MaterialRating, Material

        # Validate material exists
        material = self.db.execute(
            select(Material).where(Material.id == material_id)
        ).scalar_one_or_none()

        if not material:
            raise ValueError("Material not found")

        # Check if user already rated
        existing_rating = self.db.execute(
            select(MaterialRating).where(
                and_(MaterialRating.material_id == material_id, MaterialRating.user_id == user_id)
            )
        ).scalar_one_or_none()

        if existing_rating:
            # Update existing rating
            existing_rating.rating = rating
            existing_rating.review = review
            existing_rating.updated_at = datetime.utcnow()
        else:
            # Create new rating
            existing_rating = MaterialRating(
                id=uuid.uuid4(),
                material_id=material_id,
                user_id=user_id,
                rating=rating,
                review=review,
                created_at=datetime.utcnow()
            )
            self.db.add(existing_rating)

        self.db.commit()

        # Update material rating statistics
        self._update_material_rating(material_id)

        # Log activity
        self._log_material_activity(material_id, 'rate', user_id)

        return existing_rating

    def get_material_stats(self, school_id: uuid.UUID) -> MaterialStats:
        """Get material statistics for a school."""
        from solmaior_backend.db.models.core import Material

        # Total materials
        total_materials = self.db.execute(
            select(func.count(Material.id)).where(Material.school_id == school_id)
        ).scalar()

        # By type
        by_type = dict(self.db.execute(
            select(Material.material_type, func.count(Material.id))
            .where(Material.school_id == school_id)
            .group_by(Material.material_type)
        ).all())

        # By subject
        by_subject = dict(self.db.execute(
            select(Material.subject, func.count(Material.id))
            .where(and_(Material.school_id == school_id, Material.subject.isnot(None)))
            .group_by(Material.subject)
        ).all())

        # By grade level
        by_grade_level = dict(self.db.execute(
            select(Material.grade_level, func.count(Material.id))
            .where(and_(Material.school_id == school_id, Material.grade_level.isnot(None)))
            .group_by(Material.grade_level)
        ).all())

        # Public vs private
        public_materials = self.db.execute(
            select(func.count(Material.id)).where(
                and_(Material.school_id == school_id, Material.is_public == True)
            )
        ).scalar()

        private_materials = total_materials - public_materials

        # Download stats
        download_stats = {}  # Would need to implement download tracking

        # Rating stats
        rating_stats = {}  # Would need to calculate from ratings table

        return MaterialStats(
            total_materials=total_materials,
            by_type=by_type,
            by_subject=by_subject,
            by_grade_level=by_grade_level,
            public_materials=public_materials,
            private_materials=private_materials,
            download_stats=download_stats,
            rating_stats=rating_stats
        )

    def _update_material_rating(self, material_id: uuid.UUID) -> None:
        """Update material rating statistics."""
        from solmaior_backend.db.models.core import MaterialRating, Material

        # Calculate new average rating
        rating_stats = self.db.execute(
            select(
                func.avg(MaterialRating.rating).label('avg_rating'),
                func.count(MaterialRating.id).label('rating_count')
            ).where(MaterialRating.material_id == material_id)
        ).first()

        # Update material
        material = self.db.execute(
            select(Material).where(Material.id == material_id)
        ).scalar_one_or_none()

        if material and rating_stats:
            material.rating = rating_stats.avg_rating
            material.rating_count = rating_stats.rating_count
            self.db.commit()

    def _log_material_activity(self, material_id: uuid.UUID, action: str, user_id: uuid.UUID) -> None:
        """Log material activity."""
        from solmaior_backend.db.models.core import MaterialActivity

        activity = MaterialActivity(
            id=uuid.uuid4(),
            material_id=material_id,
            user_id=user_id,
            action=action,
            timestamp=datetime.utcnow()
        )

        self.db.add(activity)
        self.db.commit()


class FolderService:
    """Service for folder management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_folder(self, folder_data: FolderCreate, school_id: uuid.UUID,
                      created_by: uuid.UUID) -> dict:
        """Create a new folder."""
        from solmaior_backend.db.models.core import Folder

        # Validate parent folder if provided
        if folder_data.parent_id:
            parent = self.db.execute(
                select(Folder).where(
                    and_(Folder.id == folder_data.parent_id, Folder.school_id == school_id)
                )
            ).scalar_one_or_none()
            
            if not parent:
                raise ValueError("Parent folder not found")

        # Create folder
        folder = Folder(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            **folder_data.dict()
        )

        self.db.add(folder)
        self.db.commit()
        self.db.refresh(folder)

        return folder

    def get_folder_by_id(self, folder_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get folder by ID with tenant validation."""
        from solmaior_backend.db.models.core import Folder

        folder = self.db.execute(
            select(Folder).where(
                and_(Folder.id == folder_id, Folder.school_id == school_id)
            )
        ).scalar_one_or_none()

        return folder

    def get_folder_contents(self, folder_id: uuid.UUID, school_id: uuid.UUID,
                           page: int = 1, page_size: int = 20) -> Tuple[List[dict], List[dict], int, int]:
        """Get folder contents (files and subfolders)."""
        from solmaior_backend.db.models.core import File, Folder

        # Get subfolders
        folders_query = select(Folder).where(
            and_(Folder.parent_id == folder_id, Folder.school_id == school_id)
        )
        
        total_folders = self.db.execute(
            select(func.count()).select_from(folders_query.subquery())
        ).scalar()
        
        folders = self.db.execute(
            folders_query.order_by(Folder.name)
        ).scalars().all()

        # Get files
        files_query = select(File).where(
            and_(File.folder_id == folder_id, File.school_id == school_id)
        )
        
        total_files = self.db.execute(
            select(func.count()).select_from(files_query.subquery())
        ).scalar()
        
        files = self.db.execute(
            files_query.order_by(File.original_filename)
        ).scalars().all()

        return folders, files, total_folders, total_files

    def search_folders(self, search_request: FolderSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search folders with advanced filters."""
        from solmaior_backend.db.models.core import Folder

        query = select(Folder).where(Folder.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    Folder.name.ilike(search_term),
                    Folder.description.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.parent_id:
            query = query.where(Folder.parent_id == search_request.parent_id)
        if search_request.access_level:
            query = query.where(Folder.access_level == search_request.access_level)
        if search_request.created_by:
            query = query.where(Folder.created_by == search_request.created_by)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(Folder.name)
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        folders = self.db.execute(query).scalars().all()

        return folders, total


class FileManagementCombinedService:
    """Combined file management service for comprehensive operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_storage_usage(self, school_id: uuid.UUID) -> StorageUsage:
        """Get comprehensive storage usage statistics."""
        from solmaior_backend.db.models.core import File

        # Calculate total storage usage
        total_storage = 10 * 1024 * 1024 * 1024  # 10GB default limit
        used_storage = self.db.execute(
            select(func.sum(File.file_size)).where(File.school_id == school_id)
        ).scalar() or 0

        available_storage = total_storage - used_storage
        usage_percentage = Decimal(str(used_storage / total_storage * 100)) if total_storage > 0 else Decimal('0')

        # By provider
        by_provider = {}
        for provider in StorageProvider:
            provider_usage = self.db.execute(
                select(func.sum(File.file_size)).where(
                    and_(File.school_id == school_id, File.storage_provider == provider)
                )
            ).scalar() or 0
            
            by_provider[provider.value] = {
                'used': provider_usage,
                'available': total_storage  # Simplified
            }

        # By file type
        by_file_type = dict(self.db.execute(
            select(File.file_type, func.sum(File.file_size))
            .where(File.school_id == school_id)
            .group_by(File.file_type)
        ).all())

        # Growth trend (last 12 months)
        twelve_months_ago = datetime.utcnow() - timedelta(days=365)
        growth_trend = dict(self.db.execute(
            select(
                func.date_trunc('month', File.created_at).label('month'),
                func.sum(File.file_size).label('size')
            )
            .where(and_(File.school_id == school_id, File.created_at >= twelve_months_ago))
            .group_by(func.date_trunc('month', File.created_at))
            .order_by('month')
        ).all())

        return StorageUsage(
            total_storage=total_storage,
            used_storage=used_storage,
            available_storage=available_storage,
            usage_percentage=usage_percentage,
            by_provider=by_provider,
            by_file_type=by_file_type,
            growth_trend=growth_trend
        )

    def bulk_upload_files(self, bulk_request: BulkFileUpload, files_data: List[Tuple[FileUploadRequest, bytes]],
                          school_id: uuid.UUID, uploaded_by: uuid.UUID) -> List[dict]:
        """Upload multiple files in bulk."""
        file_service = FileUploadService(self.db)
        
        uploaded_files = []
        
        # Create folder if requested
        folder_id = bulk_request.folder_id
        if bulk_request.create_folder and bulk_request.folder_name:
            folder_service = FolderService(self.db)
            folder_data = FolderCreate(
                name=bulk_request.folder_name,
                description=f"Bulk upload folder created on {datetime.utcnow()}"
            )
            folder = folder_service.create_folder(folder_data, school_id, uploaded_by)
            folder_id = folder.id

        # Upload each file
        for file_request, file_content in files_data:
            try:
                if folder_id:
                    # Add folder_id to file request (would need to update schema)
                    pass
                
                uploaded_file = file_service.upload_file(file_request, file_content, school_id, uploaded_by)
                uploaded_files.append(uploaded_file)
            except Exception as e:
                # Continue with other files if one fails
                continue

        return uploaded_files

    def get_dashboard_summary(self, school_id: uuid.UUID) -> Dict[str, Any]:
        """Get file management dashboard summary."""
        file_service = FileUploadService(self.db)
        material_service = MaterialService(self.db)

        return {
            "file_stats": file_service.get_file_stats(school_id).dict(),
            "material_stats": material_service.get_material_stats(school_id).dict(),
            "storage_usage": self.get_storage_usage(school_id).dict(),
            "recent_uploads": self._get_recent_uploads(school_id),
            "popular_materials": self._get_popular_materials(school_id)
        }

    def _get_recent_uploads(self, school_id: uuid.UUID, limit: int = 10) -> List[dict]:
        """Get recent file uploads."""
        from solmaior_backend.db.models.core import File

        recent_files = self.db.execute(
            select(File).where(File.school_id == school_id)
            .order_by(desc(File.created_at))
            .limit(limit)
        ).scalars().all()

        return [
            {
                'id': str(file.id),
                'filename': file.original_filename,
                'file_type': file.file_type,
                'file_size': file.file_size,
                'uploaded_at': file.created_at.isoformat()
            }
            for file in recent_files
        ]

    def _get_popular_materials(self, school_id: uuid.UUID, limit: int = 10) -> List[dict]:
        """Get popular materials by download count."""
        from solmaior_backend.db.models.core import Material

        popular_materials = self.db.execute(
            select(Material).where(Material.school_id == school_id)
            .order_by(desc(Material.download_count))
            .limit(limit)
        ).scalars().all()

        return [
            {
                'id': str(material.id),
                'title': material.title,
                'material_type': material.material_type,
                'download_count': material.download_count,
                'rating': float(material.rating) if material.rating else None
            }
            for material in popular_materials
        ]
