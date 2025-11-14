"""REST endpoints for educational materials, purchases, and public resources."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.educational_materials import (
    EducationalMaterialCreate,
    EducationalMaterialUpdate,
    EducationalMaterialResponse,
    EducationalMaterialListResponse,
    MaterialPurchaseCreate,
    MaterialPurchaseResponse,
    MaterialPurchaseListResponse,
    PublicResourceCreate,
    PublicResourceUpdate,
    PublicResourceResponse,
    PublicResourceListResponse,
    MaterialStats,
    DownloadRequest,
)
from solmaior_backend.services.educational_material_service import EducationalMaterialService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

materials_bp = Blueprint("materials", __name__, url_prefix="/materials")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> EducationalMaterialService:
    """Get educational material service instance."""
    return EducationalMaterialService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


# ===== EDUCATIONAL MATERIAL ENDPOINTS =====

@materials_bp.get("/")
def list_materials():
    """List educational materials with filters."""
    service = _service()
    
    try:
        category = request.args.get("category")
        course_id = request.args.get("course_id")
        is_paid_str = request.args.get("is_paid")
        is_paid = None if is_paid_str is None else is_paid_str.lower() == "true"
        visible_to_public_str = request.args.get("visible_to_public")
        visible_to_public = None if visible_to_public_str is None else visible_to_public_str.lower() == "true"
        is_active_str = request.args.get("is_active", "true")
        is_active = is_active_str.lower() == "true"
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        result = service.list_materials(
            category=category,
            course_id=_parse_uuid(course_id),
            is_paid=is_paid,
            visible_to_public=visible_to_public,
            is_active=is_active,
            limit=per_page,
            offset=offset,
        )

        response = EducationalMaterialListResponse(
            items=[EducationalMaterialResponse.model_validate(m) for m in result.items],
            total=result.total,
            page=result.page,
            per_page=result.per_page,
            pages=result.pages,
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.post("/")
def create_material():
    """Create a new educational material."""
    service = _service()
    
    try:
        data = EducationalMaterialCreate(**request.get_json())
        
        # Get uploaded_by from request (should come from auth context)
        uploaded_by_id = request.get_json().get("uploaded_by_id")
        if not uploaded_by_id:
            return jsonify({"detail": "uploaded_by_id is required"}), 400
        
        material = service.create_material(
            title=data.title,
            file_url=data.file_url,
            uploaded_by_id=_parse_uuid(uploaded_by_id),
            category=data.category,
            description=data.description,
            file_type=data.file_type,
            thumbnail_url=data.thumbnail_url,
            price=data.price,
            is_paid=data.is_paid,
            visible_to_public=data.visible_to_public,
            visible_to_students=data.visible_to_students,
            course_id=data.course_id,
            tags=data.tags,
            file_size_bytes=data.file_size_bytes,
        )
        
        response = EducationalMaterialResponse.model_validate(material)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.get("/<material_id>")
def get_material(material_id: str):
    """Get a material by ID."""
    service = _service()
    
    try:
        material_uuid = _parse_uuid(material_id)
        material = service.get_material(material_uuid)
        
        response = EducationalMaterialResponse.model_validate(material)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.put("/<material_id>")
def update_material(material_id: str):
    """Update a material."""
    service = _service()
    
    try:
        material_uuid = _parse_uuid(material_id)
        data = EducationalMaterialUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        material = service.update_material(material_uuid, **updates)
        
        response = EducationalMaterialResponse.model_validate(material)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.post("/<material_id>/download")
def download_material(material_id: str):
    """Track a material download (and check access)."""
    service = _service()
    
    try:
        material_uuid = _parse_uuid(material_id)
        
        # Get user_id from request (should come from auth context)
        user_id = request.get_json().get("user_id") if request.get_json() else None
        if not user_id:
            return jsonify({"detail": "user_id is required"}), 400
        
        # Check access
        access_check = service.check_access(material_uuid, _parse_uuid(user_id))
        
        if not access_check["has_access"]:
            return jsonify({
                "has_access": False,
                "reason": access_check["reason"],
            }), 403
        
        # Track download
        material = service.track_download(material_uuid)
        
        return jsonify({
            "has_access": True,
            "download_url": material.file_url,
            "reason": access_check["reason"],
        }), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.get("/<material_id>/check-access")
def check_material_access(material_id: str):
    """Check if user has access to a material."""
    service = _service()
    
    try:
        material_uuid = _parse_uuid(material_id)
        user_id = request.args.get("user_id")
        
        if not user_id:
            return jsonify({"detail": "user_id is required"}), 400
        
        access_check = service.check_access(material_uuid, _parse_uuid(user_id))
        
        return jsonify(access_check), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


# ===== MATERIAL PURCHASE ENDPOINTS =====

@materials_bp.post("/purchases")
def create_purchase():
    """Record a material purchase."""
    service = _service()
    
    try:
        data = MaterialPurchaseCreate(**request.get_json())
        
        purchase = service.create_purchase(
            material_id=data.material_id,
            student_id=data.student_id,
            payment_id=data.payment_id,
        )
        
        response = MaterialPurchaseResponse.model_validate(purchase)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.get("/purchases")
def list_purchases():
    """List material purchases."""
    service = _service()
    
    try:
        student_id = request.args.get("student_id")
        material_id = request.args.get("material_id")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        purchases, total = service.list_purchases(
            student_id=_parse_uuid(student_id),
            material_id=_parse_uuid(material_id),
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = MaterialPurchaseListResponse(
            items=[MaterialPurchaseResponse.model_validate(p) for p in purchases],
            total=total,
            page=page,
            per_page=per_page,
            pages=pages,
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


# ===== PUBLIC RESOURCE ENDPOINTS =====

@materials_bp.get("/public-resources")
def list_public_resources():
    """List public resources."""
    service = _service()
    
    try:
        resource_type = request.args.get("resource_type")
        published_only_str = request.args.get("published_only", "true")
        published_only = published_only_str.lower() == "true"
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        resources, total = service.list_public_resources(
            resource_type=resource_type,
            published_only=published_only,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = PublicResourceListResponse(
            items=[PublicResourceResponse.model_validate(r) for r in resources],
            total=total,
            page=page,
            per_page=per_page,
            pages=pages,
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.post("/public-resources")
def create_public_resource():
    """Create a public resource."""
    service = _service()
    
    try:
        data = PublicResourceCreate(**request.get_json())
        
        # Get uploaded_by from request (should come from auth context)
        uploaded_by_id = request.get_json().get("uploaded_by_id")
        if not uploaded_by_id:
            return jsonify({"detail": "uploaded_by_id is required"}), 400
        
        resource = service.create_public_resource(
            title=data.title,
            resource_type=data.resource_type,
            uploaded_by_id=_parse_uuid(uploaded_by_id),
            description=data.description,
            file_url=data.file_url,
            external_url=data.external_url,
            thumbnail_url=data.thumbnail_url,
            tags=data.tags,
            published=data.published,
        )
        
        response = PublicResourceResponse.model_validate(resource)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.get("/public-resources/<resource_id>")
def get_public_resource(resource_id: str):
    """Get a public resource by ID."""
    service = _service()
    
    try:
        resource_uuid = _parse_uuid(resource_id)
        resource = service.get_public_resource(resource_uuid)
        
        response = PublicResourceResponse.model_validate(resource)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.put("/public-resources/<resource_id>")
def update_public_resource(resource_id: str):
    """Update a public resource."""
    service = _service()
    
    try:
        resource_uuid = _parse_uuid(resource_id)
        data = PublicResourceUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        resource = service.update_public_resource(resource_uuid, **updates)
        
        response = PublicResourceResponse.model_validate(resource)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@materials_bp.post("/public-resources/<resource_id>/track-view")
def track_resource_view(resource_id: str):
    """Track a resource view."""
    service = _service()
    
    try:
        resource_uuid = _parse_uuid(resource_id)
        resource = service.track_view(resource_uuid)
        
        return jsonify({
            "message": "View tracked successfully",
            "views_count": resource.views_count,
        }), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


# ===== STATS ENDPOINT =====

@materials_bp.get("/stats")
def get_material_stats():
    """Get material statistics."""
    service = _service()
    
    try:
        stats = service.get_material_stats()
        
        response = MaterialStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
