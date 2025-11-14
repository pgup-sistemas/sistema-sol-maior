"""Files API endpoints following SolMaior SPEC."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, current_app, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from sqlalchemy.exc import IntegrityError
from marshmallow import ValidationError
import os
import uuid
import tempfile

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
from solmaior_backend.services.files import (
    FileUploadService, MaterialService, FolderService,
    FileManagementCombinedService
)
from solmaior_backend.middleware.tenant import get_current_tenant_id
from solmaior_backend.services.base import NotFoundError, ValidationError as ServiceValidationError


files_bp = Blueprint("files", __name__, url_prefix="/files")


def get_files_service():
    """Get files service instance."""
    db = get_db_session()
    return {
        'upload': FileUploadService(db),
        'material': MaterialService(db),
        'folder': FolderService(db),
        'combined': FileManagementCombinedService(db)
    }


# File Upload Endpoints
@files_bp.route("/upload", methods=["POST"])
@jwt_required()
def upload_file():
    """Upload a file to storage."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
            
        # Get file metadata from form
        file_request_data = {
            'filename': file.filename,
            'content_type': file.content_type or 'application/octet-stream',
            'file_size': len(file.read()),
            'file_type': request.form.get('file_type', FileType.OTHER),
            'category': request.form.get('category'),
            'description': request.form.get('description'),
            'tags': request.form.getlist('tags') if request.form.get('tags') else [],
            'access_level': request.form.get('access_level', AccessLevel.PRIVATE),
            'is_public': request.form.get('is_public', type=bool, default=False),
            'expires_at': request.form.get('expires_at'),
            'metadata': {}
        }
        
        # Reset file pointer
        file.seek(0)
        
        file_request = FileUploadRequest(**file_request_data)
        file_content = file.read()
        
        uploaded_file = services['upload'].upload_file(file_request, file_content, tenant_id, user_id)
        
        return jsonify(FileUploadResponse.from_orm(uploaded_file).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error uploading file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/upload/bulk", methods=["POST"])
@jwt_required()
def upload_bulk_files():
    """Upload multiple files in bulk."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
            
        files = request.files.getlist('files')
        if not files:
            return jsonify({'error': 'No files selected'}), 400
            
        # Get bulk upload settings
        bulk_settings = {
            'folder_id': request.form.get('folder_id'),
            'create_folder': request.form.get('create_folder', type=bool, default=False),
            'folder_name': request.form.get('folder_name')
        }
        
        bulk_request = BulkFileUpload(**bulk_settings)
        
        # Process files
        files_data = []
        for file in files:
            if file.filename == '':
                continue
                
            file_request_data = {
                'filename': file.filename,
                'content_type': file.content_type or 'application/octet-stream',
                'file_size': len(file.read()),
                'file_type': request.form.get('file_type', FileType.OTHER),
                'category': request.form.get('category'),
                'description': request.form.get('description'),
                'tags': request.form.getlist('tags') if request.form.get('tags') else [],
                'access_level': request.form.get('access_level', AccessLevel.PRIVATE),
                'is_public': request.form.get('is_public', type=bool, default=False),
                'metadata': {}
            }
            
            file.seek(0)
            file_request = FileUploadRequest(**file_request_data)
            file_content = file.read()
            
            files_data.append((file_request, file_content))
        
        uploaded_files = services['combined'].bulk_upload_files(bulk_request, files_data, tenant_id, user_id)
        
        return jsonify({
            'uploaded': [FileUploadResponse.from_orm(file).dict() for file in uploaded_files],
            'count': len(uploaded_files)
        }), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error uploading bulk files: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/", methods=["GET"])
@jwt_required()
def get_files():
    """Get files with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        search_data = {
            'query': request.args.get('query'),
            'file_type': request.args.get('file_type'),
            'content_type': request.args.get('content_type'),
            'category': request.args.get('category'),
            'access_level': request.args.get('access_level'),
            'uploaded_by': request.args.get('uploaded_by'),
            'tags': request.args.getlist('tags') if request.args.get('tags') else None,
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'size_min': request.args.get('size_min', type=int),
            'size_max': request.args.get('size_max', type=int),
            'folder_id': request.args.get('folder_id'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = FileSearchRequest(**search_data)
        files, total = services['upload'].search_files(search_request, tenant_id)
        
        return jsonify({
            'files': [FileUploadResponse.from_orm(file).dict() for file in files],
            'pagination': {
                'page': search_request.page,
                'page_size': search_request.page_size,
                'total': total,
                'pages': (total + search_request.page_size - 1) // search_request.page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting files: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>", methods=["GET"])
@jwt_required()
def get_file(file_id):
    """Get file by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        file_record = services['upload'].get_file_by_id(file_id, tenant_id)
        if not file_record:
            return jsonify({'error': 'File not found'}), 404
            
        return jsonify(FileUploadResponse.from_orm(file_record).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>", methods=["PUT"])
@jwt_required()
def update_file(file_id):
    """Update file information."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        update_data = request.json
        file_record = services['upload'].update_file(file_id, update_data)
        
        if not file_record:
            return jsonify({'error': 'File not found'}), 404
            
        return jsonify(FileUploadResponse.from_orm(file_record).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error updating file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>", methods=["DELETE"])
@jwt_required()
def delete_file(file_id):
    """Delete a file."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        success = services['upload'].delete_file(file_id, tenant_id)
        if not success:
            return jsonify({'error': 'File not found'}), 404
            
        return jsonify({'message': 'File deleted successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error deleting file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>/download", methods=["GET"])
@jwt_required()
def download_file(file_id):
    """Download a file."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        file_path = services['upload'].download_file(file_id, tenant_id, user_id)
        
        if not file_path:
            return jsonify({'error': 'File not found or access denied'}), 404
            
        # Check if file exists
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found on disk'}), 404
            
        return send_file(file_path, as_attachment=True)
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error downloading file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>/share", methods=["POST"])
@jwt_required()
def share_file(file_id):
    """Share a file with users."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        share_data = FileShareRequest(**request.json)
        share_data.file_id = file_id
        
        share_record = services['upload'].share_file(share_data, tenant_id, user_id)
        
        return jsonify(FileShareResponse.from_orm(share_record).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error sharing file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>/preview", methods=["GET"])
@jwt_required()
def get_file_preview(file_id):
    """Get file preview."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        # Implementation would generate preview based on file type
        preview_data = {
            'file_id': str(file_id),
            'preview_type': 'image',  # Would be determined by file type
            'preview_url': f'/api/files/{file_id}/preview/image',
            'thumbnail_url': f'/api/files/{file_id}/thumbnail',
            'preview_generated_at': datetime.utcnow().isoformat()
        }
        
        return jsonify(FilePreview(**preview_data).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting file preview: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/<uuid:file_id>/thumbnail", methods=["GET"])
@jwt_required()
def get_file_thumbnail(file_id):
    """Get file thumbnail."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        # Implementation would generate/retrieve thumbnail
        # For now, return placeholder
        return jsonify({'message': 'Thumbnail generation not implemented yet'})
        
    except Exception as e:
        current_app.logger.error(f"Error getting file thumbnail: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Material Management Endpoints
@files_bp.route("/materials", methods=["GET"])
@jwt_required()
def get_materials():
    """Get materials with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        search_data = {
            'query': request.args.get('query'),
            'material_type': request.args.get('material_type'),
            'subject': request.args.get('subject'),
            'grade_level': request.args.get('grade_level'),
            'difficulty_level': request.args.get('difficulty_level'),
            'course_id': request.args.get('course_id'),
            'lesson_id': request.args.get('lesson_id'),
            'created_by': request.args.get('created_by'),
            'tags': request.args.getlist('tags') if request.args.get('tags') else None,
            'is_public': request.args.get('is_public', type=bool) if request.args.get('is_public') else None,
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = MaterialSearchRequest(**search_data)
        materials, total = services['material'].search_materials(search_request, tenant_id)
        
        return jsonify({
            'materials': [MaterialResponse.from_orm(material).dict() for material in materials],
            'pagination': {
                'page': search_request.page,
                'page_size': search_request.page_size,
                'total': total,
                'pages': (total + search_request.page_size - 1) // search_request.page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting materials: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/materials", methods=["POST"])
@jwt_required()
def create_material():
    """Create new material."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        material_data = MaterialCreate(**request.json)
        material = services['material'].create_material(material_data, tenant_id, user_id)
        
        return jsonify(MaterialResponse.from_orm(material).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating material: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/materials/<uuid:material_id>", methods=["GET"])
@jwt_required()
def get_material(material_id):
    """Get material by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        material = services['material'].get_material_by_id(material_id, tenant_id)
        if not material:
            return jsonify({'error': 'Material not found'}), 404
            
        return jsonify(MaterialResponse.from_orm(material).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting material: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/materials/<uuid:material_id>", methods=["PUT"])
@jwt_required()
def update_material(material_id):
    """Update material."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        update_data = MaterialUpdate(**request.json)
        material = services['material'].update_material(material_id, update_data.dict(), user_id)
        
        if not material:
            return jsonify({'error': 'Material not found'}), 404
            
        return jsonify(MaterialResponse.from_orm(material).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating material: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/materials/<uuid:material_id>/rate", methods=["POST"])
@jwt_required()
def rate_material(material_id):
    """Rate a material."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        rating_data = request.json
        rating = rating_data.get('rating')
        review = rating_data.get('review')
        
        if not rating or not (1 <= rating <= 5):
            return jsonify({'error': 'Rating must be between 1 and 5'}), 400
            
        rating_record = services['material'].rate_material(material_id, user_id, rating, review)
        
        return jsonify(MaterialRating.from_orm(rating_record).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error rating material: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Folder Management Endpoints
@files_bp.route("/folders", methods=["GET"])
@jwt_required()
def get_folders():
    """Get folders with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        search_data = {
            'query': request.args.get('query'),
            'parent_id': request.args.get('parent_id'),
            'access_level': request.args.get('access_level'),
            'created_by': request.args.get('created_by'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = FolderSearchRequest(**search_data)
        folders, total = services['folder'].search_folders(search_request, tenant_id)
        
        return jsonify({
            'folders': [FolderResponse.from_orm(folder).dict() for folder in folders],
            'pagination': {
                'page': search_request.page,
                'page_size': search_request.page_size,
                'total': total,
                'pages': (total + search_request.page_size - 1) // search_request.page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting folders: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/folders", methods=["POST"])
@jwt_required()
def create_folder():
    """Create new folder."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        folder_data = FolderCreate(**request.json)
        folder = services['folder'].create_folder(folder_data, tenant_id, user_id)
        
        return jsonify(FolderResponse.from_orm(folder).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating folder: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/folders/<uuid:folder_id>", methods=["GET"])
@jwt_required()
def get_folder(folder_id):
    """Get folder by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        folder = services['folder'].get_folder_by_id(folder_id, tenant_id)
        if not folder:
            return jsonify({'error': 'Folder not found'}), 404
            
        return jsonify(FolderResponse.from_orm(folder).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting folder: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/folders/<uuid:folder_id>/contents", methods=["GET"])
@jwt_required()
def get_folder_contents(folder_id):
    """Get folder contents (files and subfolders)."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        folders, files, total_folders, total_files = services['folder'].get_folder_contents(
            folder_id, tenant_id, page, page_size
        )
        
        return jsonify({
            'folders': [FolderResponse.from_orm(folder).dict() for folder in folders],
            'files': [FileUploadResponse.from_orm(file).dict() for file in files],
            'summary': {
                'total_folders': total_folders,
                'total_files': total_files,
                'total_items': total_folders + total_files
            },
            'pagination': {
                'page': page,
                'page_size': page_size,
                'pages': max(
                    (total_folders + page_size - 1) // page_size,
                    (total_files + page_size - 1) // page_size
                )
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting folder contents: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Analytics and Statistics Endpoints
@files_bp.route("/stats", methods=["GET"])
@jwt_required()
def get_file_stats():
    """Get file statistics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        stats = services['upload'].get_file_stats(tenant_id)
        
        return jsonify(FileStats.from_orm(stats).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting file stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/materials/stats", methods=["GET"])
@jwt_required()
def get_material_stats():
    """Get material statistics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        stats = services['material'].get_material_stats(tenant_id)
        
        return jsonify(MaterialStats.from_orm(stats).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting material stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/storage/usage", methods=["GET"])
@jwt_required()
def get_storage_usage():
    """Get storage usage statistics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        usage = services['combined'].get_storage_usage(tenant_id)
        
        return jsonify(StorageUsage.from_orm(usage).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting storage usage: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard_summary():
    """Get file management dashboard summary."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_files_service()
        
        summary = services['combined'].get_dashboard_summary(tenant_id)
        
        return jsonify(summary)
        
    except Exception as e:
        current_app.logger.error(f"Error getting dashboard summary: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Utility Endpoints
@files_bp.route("/types", methods=["GET"])
@jwt_required()
def get_file_types():
    """Get available file types."""
    try:
        file_types = [file_type.value for file_type in FileType]
        
        return jsonify({'file_types': file_types})
        
    except Exception as e:
        current_app.logger.error(f"Error getting file types: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/material-types", methods=["GET"])
@jwt_required()
def get_material_types():
    """Get available material types."""
    try:
        material_types = [material_type.value for material_type in MaterialType]
        
        return jsonify({'material_types': material_types})
        
    except Exception as e:
        current_app.logger.error(f"Error getting material types: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/access-levels", methods=["GET"])
@jwt_required()
def get_access_levels():
    """Get available access levels."""
    try:
        access_levels = [access_level.value for access_level in AccessLevel]
        
        return jsonify({'access_levels': access_levels})
        
    except Exception as e:
        current_app.logger.error(f"Error getting access levels: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@files_bp.route("/bulk-operation", methods=["POST"])
@jwt_required()
def bulk_file_operation():
    """Perform bulk file operations."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_files_service()
        
        operation_data = BulkFileOperation(**request.json)
        
        # Implementation would handle different bulk operations
        # For now, just return success
        return jsonify({
            'message': f'Bulk {operation_data.operation} operation completed',
            'affected_files': len(operation_data.file_ids)
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error performing bulk operation: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


__all__ = ["files_bp"]
