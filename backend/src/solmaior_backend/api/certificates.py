"""REST endpoints for certificates."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.certificates import (
    CertificateCreate,
    CertificateUpdate,
    CertificateResponse,
    CertificateWithDetails,
    CertificateListResponse,
    CertificateValidationResponse,
    CertificateGenerateRequest,
    CertificateStats,
)
from solmaior_backend.services.certificate_service import CertificateService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

certificates_bp = Blueprint("certificates", __name__, url_prefix="/certificates")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> CertificateService:
    """Get certificate service instance."""
    return CertificateService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


@certificates_bp.get("/")
def list_certificates():
    """List certificates with filters."""
    service = _service()
    
    try:
        student_id = request.args.get("student_id")
        course_id = request.args.get("course_id")
        year = request.args.get("year")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        certificates, total = service.list_certificates(
            student_id=_parse_uuid(student_id),
            course_id=_parse_uuid(course_id),
            year=int(year) if year else None,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = CertificateListResponse(
            items=[CertificateResponse.model_validate(c) for c in certificates],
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


@certificates_bp.post("/")
def create_certificate():
    """Create and issue a new certificate."""
    service = _service()
    
    try:
        data = CertificateCreate(**request.get_json())
        
        # Get issued_by from request (should come from auth context)
        issued_by_id = request.get_json().get("issued_by_id")
        if not issued_by_id:
            return jsonify({"detail": "issued_by_id is required"}), 400
        
        certificate = service.create_certificate(
            student_id=data.student_id,
            course_id=data.course_id,
            issued_by_id=_parse_uuid(issued_by_id),
            issue_date=data.issue_date,
            hours_completed=data.hours_completed,
            grade=data.grade,
            template_used=data.template_used,
            notes=data.notes,
            generate_pdf=data.generate_pdf,
        )
        
        response = CertificateResponse.model_validate(certificate)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@certificates_bp.get("/<certificate_id>")
def get_certificate(certificate_id: str):
    """Get a certificate by ID."""
    service = _service()
    
    try:
        certificate_uuid = _parse_uuid(certificate_id)
        certificate = service.get_certificate(certificate_uuid)
        
        response = CertificateResponse.model_validate(certificate)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@certificates_bp.put("/<certificate_id>")
def update_certificate(certificate_id: str):
    """Update a certificate (limited fields)."""
    service = _service()
    
    try:
        certificate_uuid = _parse_uuid(certificate_id)
        data = CertificateUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        certificate = service.update_certificate(certificate_uuid, **updates)
        
        response = CertificateResponse.model_validate(certificate)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@certificates_bp.get("/validate/<code>")
def validate_certificate(code: str):
    """Validate a certificate by code (PUBLIC endpoint - no auth required)."""
    service = _service()
    
    try:
        validation = service.validate_certificate(code)
        
        response = CertificateValidationResponse(
            valid=validation["valid"],
            certificate=CertificateWithDetails(**validation["certificate"].__dict__) if validation["valid"] else None,
            message=validation.get("message", "Certificate is valid"),
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except Exception as e:
        return jsonify({
            "valid": False,
            "certificate": None,
            "message": str(e),
        }), 200  # Return 200 even for invalid to not leak info


@certificates_bp.post("/<certificate_id>/regenerate-pdf")
def regenerate_pdf(certificate_id: str):
    """Regenerate PDF for a certificate."""
    service = _service()
    
    try:
        certificate_uuid = _parse_uuid(certificate_id)
        data = request.get_json() or {}
        
        template = data.get("template")
        include_qr_code = data.get("include_qr_code", True)
        
        certificate = service.regenerate_pdf(
            certificate_uuid,
            template=template,
            include_qr_code=include_qr_code,
        )
        
        response = CertificateResponse.model_validate(certificate)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@certificates_bp.get("/stats")
def get_certificate_stats():
    """Get certificate statistics."""
    service = _service()
    
    try:
        stats = service.get_certificate_stats()
        
        response = CertificateStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
