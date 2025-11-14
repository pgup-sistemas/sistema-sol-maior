"""Tests for Files API endpoints."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from flask import Flask
import io

from solmaior_backend.api.files import files_bp
from solmaior_backend.api.schemas.files import (
    FileUploadRequest, FileSearchRequest, MaterialCreate, MaterialUpdate,
    FolderCreate, FileShareRequest, BulkFileUpload
)
from solmaior_backend.services.files import (
    FileUploadService, MaterialService, FolderService
)


@pytest.fixture
def files_app():
    """Create Flask app with files blueprint."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.register_blueprint(files_bp)
    return app


@pytest.fixture
def files_client(files_app):
    """Create test client for files API."""
    return files_app.test_client()


@pytest.fixture
def mock_files_services():
    """Mock files services."""
    with patch('solmaior_backend.api.files.get_files_service') as mock_get:
        mock_services = {
            'upload': Mock(spec=FileUploadService),
            'material': Mock(spec=MaterialService),
            'folder': Mock(spec=FolderService),
            'combined': Mock()
        }
        mock_get.return_value = mock_services
        yield mock_services


class TestFileUploadAPI:
    """Test file upload API endpoints."""
    
    def test_upload_file_success(self, files_client, mock_files_services):
        """Test successful file upload."""
        # Setup
        mock_file = Mock()
        mock_file.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_file.filename = 'test_document.pdf'
        mock_file.original_filename = 'test_document.pdf'
        mock_file.file_size = 1024
        mock_file.content_type = 'application/pdf'
        mock_file.file_type = 'document'
        mock_file.uploaded_by_id = '123e4567-e89b-12d3-a456-426614174001'
        mock_file.created_at = datetime.utcnow()
        
        mock_files_services['upload'].upload_file.return_value = mock_file
        
        # Create test file data
        file_data = io.BytesIO(b'test file content')
        
        # Execute
        response = files_client.post(
            '/api/files/upload',
            data={
                'file': (file_data, 'test_document.pdf'),
                'file_type': 'document',
                'category': 'lesson_material',
                'description': 'Test document'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['filename'] == 'test_document.pdf'
        assert data['file_type'] == 'document'
        assert data['file_size'] == 1024
        
        mock_files_services['upload'].upload_file.assert_called_once()
    
    def test_upload_file_no_file(self, files_client):
        """Test file upload without file."""
        # Execute
        response = files_client.post(
            '/api/files/upload',
            data={},
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'No file provided' in data['error']
    
    def test_get_files_success(self, files_client, mock_files_services):
        """Test successful files retrieval."""
        # Setup
        mock_files = [Mock(), Mock()]
        for i, file in enumerate(mock_files):
            file.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            file.filename = f'file_{i}.pdf'
            file.file_type = 'document'
            file.file_size = 1024 * (i + 1)
            file.uploaded_by_id = '123e4567-e89b-12d3-a456-426614174001'
            file.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_files_services['upload'].search_files.return_value = (mock_files, 2)
        
        # Execute
        response = files_client.get(
            '/api/files/',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['files']) == 2
        assert data['pagination']['total'] == 2
        
        mock_files_services['upload'].search_files.assert_called_once()
    
    def test_get_file_by_id_success(self, files_client, mock_files_services):
        """Test successful file retrieval by ID."""
        # Setup
        file_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_file = Mock()
        mock_file.id = file_id
        mock_file.filename = 'test_document.pdf'
        mock_file.file_type = 'document'
        mock_file.file_size = 1024
        mock_file.created_at = datetime.utcnow()
        
        mock_files_services['upload'].get_file_by_id.return_value = mock_file
        
        # Execute
        response = files_client.get(
            f'/api/files/{file_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == file_id
        assert data['filename'] == 'test_document.pdf'
        
        mock_files_services['upload'].get_file_by_id.assert_called_once_with(file_id)
    
    def test_delete_file_success(self, files_client, mock_files_services):
        """Test successful file deletion."""
        # Setup
        file_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_files_services['upload'].delete_file.return_value = True
        
        # Execute
        response = files_client.delete(
            f'/api/files/{file_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data
        assert 'deleted successfully' in data['message']
        
        mock_files_services['upload'].delete_file.assert_called_once_with(file_id)
    
    def test_share_file_success(self, files_client, mock_files_services):
        """Test successful file sharing."""
        # Setup
        file_id = '123e4567-e89b-12d3-a456-426614174000'
        share_data = {
            'access_level': 'public',
            'can_download': True,
            'can_view': True,
            'shared_with_email': 'test@example.com'
        }
        
        mock_share = Mock()
        mock_share.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_share.file_id = file_id
        mock_share.share_token = 'share_abc123'
        mock_share.access_level = share_data['access_level']
        mock_share.created_at = datetime.utcnow()
        
        mock_files_services['upload'].share_file.return_value = mock_share
        
        # Execute
        response = files_client.post(
            f'/api/files/{file_id}/share',
            json=share_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['file_id'] == file_id
        assert data['access_level'] == share_data['access_level']
        
        mock_files_services['upload'].share_file.assert_called_once()


class TestMaterialsAPI:
    """Test materials API endpoints."""
    
    def test_create_material_success(self, files_client, mock_files_services):
        """Test successful material creation."""
        # Setup
        material_data = {
            'title': 'Test Material',
            'description': 'Test material description',
            'material_type': 'lesson_plan',
            'subject': 'Music Theory',
            'grade_level': 'Beginner',
            'content': 'Material content here'
        }
        
        mock_material = Mock()
        mock_material.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_material.title = material_data['title']
        mock_material.description = material_data['description']
        mock_material.material_type = material_data['material_type']
        mock_material.subject = material_data['subject']
        mock_material.status = 'draft'
        mock_material.created_at = datetime.utcnow()
        
        mock_files_services['material'].create_material.return_value = mock_material
        
        # Execute
        response = files_client.post(
            '/api/files/materials',
            json=material_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['title'] == material_data['title']
        assert data['material_type'] == material_data['material_type']
        assert data['status'] == 'draft'
        
        mock_files_services['material'].create_material.assert_called_once()
    
    def test_get_materials_success(self, files_client, mock_files_services):
        """Test successful materials retrieval."""
        # Setup
        mock_materials = [Mock(), Mock()]
        for i, material in enumerate(mock_materials):
            material.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            material.title = f'Material {i}'
            material.material_type = 'lesson_plan'
            material.subject = 'Music Theory'
            material.status = 'published'
            material.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_files_services['material'].search_materials.return_value = (mock_materials, 2)
        
        # Execute
        response = files_client.get(
            '/api/files/materials',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['materials']) == 2
        assert data['pagination']['total'] == 2
        
        mock_files_services['material'].search_materials.assert_called_once()
    
    def test_get_material_by_id_success(self, files_client, mock_files_services):
        """Test successful material retrieval by ID."""
        # Setup
        material_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_material = Mock()
        mock_material.id = material_id
        mock_material.title = 'Test Material'
        mock_material.material_type = 'lesson_plan'
        mock_material.subject = 'Music Theory'
        mock_material.status = 'published'
        mock_material.created_at = datetime.utcnow()
        
        mock_files_services['material'].get_material_by_id.return_value = mock_material
        
        # Execute
        response = files_client.get(
            f'/api/files/materials/{material_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == material_id
        assert data['title'] == 'Test Material'
        
        mock_files_services['material'].get_material_by_id.assert_called_once_with(material_id)
    
    def test_update_material_success(self, files_client, mock_files_services):
        """Test successful material update."""
        # Setup
        material_id = '123e4567-e89b-12d3-a456-426614174000'
        update_data = {
            'title': 'Updated Material',
            'description': 'Updated description',
            'status': 'published'
        }
        
        mock_material = Mock()
        mock_material.id = material_id
        mock_material.title = update_data['title']
        mock_material.description = update_data['description']
        mock_material.status = update_data['status']
        mock_material.updated_at = datetime.utcnow()
        
        mock_files_services['material'].update_material.return_value = mock_material
        
        # Execute
        response = files_client.put(
            f'/api/files/materials/{material_id}',
            json=update_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['title'] == update_data['title']
        assert data['status'] == update_data['status']
        
        mock_files_services['material'].update_material.assert_called_once()
    
    def test_rate_material_success(self, files_client, mock_files_services):
        """Test successful material rating."""
        # Setup
        material_id = '123e4567-e89b-12d3-a456-426614174000'
        rating_data = {
            'rating': 5,
            'review': 'Excellent material!'
        }
        
        mock_rating = Mock()
        mock_rating.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_rating.material_id = material_id
        mock_rating.rating = rating_data['rating']
        mock_rating.review = rating_data['review']
        mock_rating.created_at = datetime.utcnow()
        
        mock_files_services['material'].rate_material.return_value = mock_rating
        
        # Execute
        response = files_client.post(
            f'/api/files/materials/{material_id}/rate',
            json=rating_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['rating'] == rating_data['rating']
        assert data['review'] == rating_data['review']
        
        mock_files_services['material'].rate_material.assert_called_once()


class TestFoldersAPI:
    """Test folders API endpoints."""
    
    def test_create_folder_success(self, files_client, mock_files_services):
        """Test successful folder creation."""
        # Setup
        folder_data = {
            'name': 'Test Folder',
            'description': 'Test folder description',
            'parent_id': None,
            'access_level': 'private'
        }
        
        mock_folder = Mock()
        mock_folder.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_folder.name = folder_data['name']
        mock_folder.description = folder_data['description']
        mock_folder.parent_id = folder_data['parent_id']
        mock_folder.access_level = folder_data['access_level']
        mock_folder.created_at = datetime.utcnow()
        
        mock_files_services['folder'].create_folder.return_value = mock_folder
        
        # Execute
        response = files_client.post(
            '/api/files/folders',
            json=folder_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['name'] == folder_data['name']
        assert data['access_level'] == folder_data['access_level']
        
        mock_files_services['folder'].create_folder.assert_called_once()
    
    def test_get_folders_success(self, files_client, mock_files_services):
        """Test successful folders retrieval."""
        # Setup
        mock_folders = [Mock(), Mock()]
        for i, folder in enumerate(mock_folders):
            folder.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            folder.name = f'Folder {i}'
            folder.parent_id = None
            folder.access_level = 'private'
            folder.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_files_services['folder'].search_folders.return_value = (mock_folders, 2)
        
        # Execute
        response = files_client.get(
            '/api/files/folders',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['folders']) == 2
        assert data['pagination']['total'] == 2
        
        mock_files_services['folder'].search_folders.assert_called_once()
    
    def test_get_folder_contents_success(self, files_client, mock_files_services):
        """Test successful folder contents retrieval."""
        # Setup
        folder_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_folders = [Mock()]
        mock_files = [Mock(), Mock()]
        
        # Setup folder mock
        mock_folders[0].id = '123e4567-e89b-12d3-a456-426614174001'
        mock_folders[0].name = 'Subfolder'
        mock_folders[0].created_at = datetime.utcnow()
        
        # Setup files mock
        for i, file in enumerate(mock_files):
            file.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            file.filename = f'file_{i}.pdf'
            file.file_type = 'document'
            file.created_at = datetime.utcnow()
        
        mock_files_services['folder'].get_folder_contents.return_value = (
            mock_folders, mock_files, 1, 2
        )
        
        # Execute
        response = files_client.get(
            f'/api/files/folders/{folder_id}/contents',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['folders']) == 1
        assert len(data['files']) == 2
        assert data['summary']['total_folders'] == 1
        assert data['summary']['total_files'] == 2
        
        mock_files_services['folder'].get_folder_contents.assert_called_once_with(folder_id, 1, 20)


class TestFilesAnalyticsAPI:
    """Test files analytics API endpoints."""
    
    def test_get_file_stats_success(self, files_client, mock_files_services):
        """Test successful file statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_files = 1000
        mock_stats.total_size = 1073741824  # 1GB
        mock_stats.files_by_type = {'document': 400, 'image': 300, 'video': 200, 'other': 100}
        mock_stats.uploads_this_month = 150
        mock_stats.storage_used_percentage = 25.5
        
        mock_files_services['upload'].get_file_stats.return_value = mock_stats
        
        # Execute
        response = files_client.get(
            '/api/files/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_files'] == 1000
        assert data['uploads_this_month'] == 150
        
        mock_files_services['upload'].get_file_stats.assert_called_once()
    
    def test_get_material_stats_success(self, files_client, mock_files_services):
        """Test successful material statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_materials = 500
        mock_stats.published_materials = 400
        mock_stats.materials_by_type = {'lesson_plan': 200, 'exercise': 150, 'reference': 100, 'other': 50}
        mock_stats.average_rating = 4.2
        mock_stats.total_downloads = 5000
        
        mock_files_services['material'].get_material_stats.return_value = mock_stats
        
        # Execute
        response = files_client.get(
            '/api/files/materials/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_materials'] == 500
        assert data['average_rating'] == 4.2
        
        mock_files_services['material'].get_material_stats.assert_called_once()
    
    def test_get_storage_usage_success(self, files_client, mock_files_services):
        """Test successful storage usage retrieval."""
        # Setup
        mock_usage = Mock()
        mock_usage.total_storage = 10737418240  # 10GB
        mock_usage.used_storage = 2684354560  # 2.5GB
        mock_usage.available_storage = 8053067180  # 7.5GB
        mock_usage.usage_percentage = 25.0
        mock_usage.files_count = 1000
        mock_usage.materials_count = 500
        
        mock_files_services['combined'].get_storage_usage.return_value = mock_usage
        
        # Execute
        response = files_client.get(
            '/api/files/storage/usage',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['usage_percentage'] == 25.0
        assert data['files_count'] == 1000
        
        mock_files_services['combined'].get_storage_usage.assert_called_once()
    
    def test_get_dashboard_summary_success(self, files_client, mock_files_services):
        """Test successful dashboard summary retrieval."""
        # Setup
        mock_summary = {
            'files': {
                'total': 1000,
                'uploads_this_month': 150,
                'storage_used': 2684354560
            },
            'materials': {
                'total': 500,
                'published': 400,
                'average_rating': 4.2
            },
            'folders': {
                'total': 50,
                'root_folders': 10
            }
        }
        
        mock_files_services['combined'].get_dashboard_summary.return_value = mock_summary
        
        # Execute
        response = files_client.get(
            '/api/files/dashboard',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'files' in data
        assert 'materials' in data
        assert 'folders' in data
        
        mock_files_services['combined'].get_dashboard_summary.assert_called_once()


class TestFilesErrors:
    """Test files API error handling."""
    
    def test_upload_file_validation_error(self, files_client, mock_files_services):
        """Test file upload with validation error."""
        # Setup - invalid file type
        file_data = io.BytesIO(b'test file content')
        
        # Execute
        response = files_client.post(
            '/api/files/upload',
            data={
                'file': (file_data, 'test_file.txt'),
                'file_type': 'invalid_type',  # Invalid file type
                'description': 'Test file'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_get_file_not_found(self, files_client, mock_files_services):
        """Test getting non-existent file."""
        # Setup
        file_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_files_services['upload'].get_file_by_id.return_value = None
        
        # Execute
        response = files_client.get(
            f'/api/files/{file_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert 'not found' in data['error'].lower()
    
    def test_create_material_validation_error(self, files_client, mock_files_services):
        """Test material creation with validation error."""
        # Setup - invalid data
        material_data = {
            'title': '',  # Empty title should fail validation
            'material_type': 'invalid_type',  # Invalid material type
            'content': ''  # Empty content
        }
        
        # Execute
        response = files_client.post(
            '/api/files/materials',
            json=material_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_rate_material_invalid_rating(self, files_client, mock_files_services):
        """Test material rating with invalid rating value."""
        # Setup
        material_id = '123e4567-e89b-12d3-a456-426614174000'
        rating_data = {
            'rating': 6,  # Invalid rating (should be 1-5)
            'review': 'Test review'
        }
        
        # Execute
        response = files_client.post(
            f'/api/files/materials/{material_id}/rate',
            json=rating_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'rating' in data['error'].lower()
    
    def test_unauthorized_access(self, files_client):
        """Test unauthorized access to files endpoints."""
        # Execute
        response = files_client.get('/api/files/')
        
        # Assert
        assert response.status_code == 401
    
    def test_service_error_handling(self, files_client, mock_files_services):
        """Test handling of service layer errors."""
        # Setup
        mock_files_services['upload'].search_files.side_effect = Exception("Storage service error")
        
        # Execute
        response = files_client.get(
            '/api/files/',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 500
        data = response.get_json()
        assert 'error' in data
    
    def test_bulk_file_upload_success(self, files_client, mock_files_services):
        """Test successful bulk file upload."""
        # Setup
        bulk_data = {
            'folder_id': '123e4567-e89b-12d3-a456-426614174000',
            'create_folder': False
        }
        
        mock_uploaded_files = [Mock(), Mock()]
        for i, file in enumerate(mock_uploaded_files):
            file.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            file.filename = f'file_{i}.pdf'
            file.file_type = 'document'
            file.created_at = datetime.utcnow()
        
        mock_files_services['combined'].bulk_upload_files.return_value = mock_uploaded_files
        
        # Create test files
        file1 = io.BytesIO(b'test file content 1')
        file2 = io.BytesIO(b'test file content 2')
        
        # Execute
        response = files_client.post(
            '/api/files/upload/bulk',
            data={
                'folder_id': '123e4567-e89b-12d3-a456-426614174000',
                'files': [(file1, 'file1.pdf'), (file2, 'file2.pdf')]
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert len(data['uploaded']) == 2
        assert data['count'] == 2
        
        mock_files_services['combined'].bulk_upload_files.assert_called_once()
    
    def test_get_file_preview_success(self, files_client, mock_files_services):
        """Test successful file preview retrieval."""
        # Setup
        file_id = '123e4567-e89b-12d3-a456-426614174000'
        
        # Execute
        response = files_client.get(
            f'/api/files/{file_id}/preview',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'preview_type' in data
        assert 'preview_url' in data
        assert 'thumbnail_url' in data
