"""REST endpoints for enrollment renewals."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.renewals import (
    EnrollmentRenewalCreate,
    EnrollmentRenewalBatchCreate,
    EnrollmentRenewalUpdate,
    EnrollmentRenewalResponse,
    EnrollmentRenewalWithDetails,
    EnrollmentRenewalListResponse,
    EnrollmentRenewalConfirmRequest,
    EnrollmentRenewalDeclineRequest,
    EnrollmentRenewalRemindRequest,
    EnrollmentRenewalBatchResult,
    RenewalStats,
    RenewalProjection,
)
from solmaior_backend.services.renewal_service import RenewalService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

renewals_bp = Blueprint("renewals", __name__, url_prefix="/renewals")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> RenewalService:
    """Get renewal service instance."""
    return RenewalService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


@renewals_bp.get("/")
def list_renewals():
    """List enrollment renewals with filters."""
    service = _service()
    
    try:
        renewal_year = request.args.get("renewal_year")
        status = request.args.get("status")
        student_id = request.args.get("student_id")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        renewals, total = service.list_renewals(
            renewal_year=int(renewal_year) if renewal_year else None,
            status=status,
            student_id=_parse_uuid(student_id),
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = EnrollmentRenewalListResponse(
            items=[EnrollmentRenewalResponse.model_validate(r) for r in renewals],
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


@renewals_bp.post("/")
def create_renewal():
    """Create a single renewal invitation."""
    service = _service()
    
    try:
        data = EnrollmentRenewalCreate(**request.get_json())
        
        renewal = service.create_renewal(
            student_id=data.student_id,
            course_id=data.course_id,
            renewal_year=data.renewal_year,
            renewal_period=data.renewal_period,
            previous_contract_id=data.previous_contract_id,
            new_monthly_amount=data.new_monthly_amount,
            discount_offered=data.discount_offered,
            early_bird_discount=data.early_bird_discount,
            notes=data.notes,
            expiration_days=60 if not data.expires_at else None,
        )
        
        response = EnrollmentRenewalResponse.model_validate(renewal)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.post("/batch")
def create_batch_renewals():
    """Create renewal invitations in batch."""
    service = _service()
    
    try:
        data = EnrollmentRenewalBatchCreate(**request.get_json())
        
        renewals = service.generate_batch_renewals(
            renewal_year=data.renewal_year,
            renewal_period=data.renewal_period,
            student_ids=data.student_ids,
            course_ids=data.course_ids,
            discount_offered=data.discount_offered,
            early_bird_discount=data.early_bird_discount,
            early_bird_deadline_days=data.early_bird_deadline_days,
            expiration_days=data.expiration_days,
        )
        
        response = EnrollmentRenewalBatchResult(
            success=True,
            created_count=len(renewals),
            failed_count=0,
            renewals_created=[r.id for r in renewals],
            errors=[],
        )
        
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.get("/<renewal_id>")
def get_renewal(renewal_id: str):
    """Get a renewal by ID."""
    service = _service()
    
    try:
        renewal_uuid = _parse_uuid(renewal_id)
        renewal = service.get_renewal(renewal_uuid)
        
        response = EnrollmentRenewalResponse.model_validate(renewal)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.put("/<renewal_id>")
def update_renewal(renewal_id: str):
    """Update a renewal (limited fields)."""
    service = _service()
    
    try:
        renewal_uuid = _parse_uuid(renewal_id)
        
        # Use dict directly for updates since schema has many optional fields
        updates = request.get_json()
        
        # Validate only the fields that are present
        if "new_monthly_amount" in updates:
            updates["new_monthly_amount"] = float(updates["new_monthly_amount"])
        if "discount_offered" in updates:
            updates["discount_offered"] = float(updates["discount_offered"])
        
        # Direct update to service
        renewal = service.get_renewal(renewal_uuid)
        
        # Update allowed fields
        for field in ["new_monthly_amount", "discount_offered", "early_bird_discount", 
                      "reserved_lesson_slot_id", "notes", "expires_at"]:
            if field in updates:
                setattr(renewal, field, updates[field])
        
        service.session.flush()
        
        response = EnrollmentRenewalResponse.model_validate(renewal)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.post("/<renewal_id>/confirm")
def confirm_renewal(renewal_id: str):
    """Confirm a renewal (by guardian)."""
    service = _service()
    
    try:
        renewal_uuid = _parse_uuid(renewal_id)
        data = EnrollmentRenewalConfirmRequest(**request.get_json())
        
        renewal = service.confirm_renewal(
            renewal_uuid,
            confirmed_by_guardian_id=data.guardian_id,
            preferred_lesson_slot_id=data.preferred_lesson_slot_id,
            notes=data.notes,
        )
        
        response = EnrollmentRenewalResponse.model_validate(renewal)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.post("/<renewal_id>/decline")
def decline_renewal(renewal_id: str):
    """Decline a renewal."""
    service = _service()
    
    try:
        renewal_uuid = _parse_uuid(renewal_id)
        data = EnrollmentRenewalDeclineRequest(**request.get_json())
        
        renewal = service.decline_renewal(
            renewal_uuid,
            decline_reason=data.decline_reason,
        )
        
        response = EnrollmentRenewalResponse.model_validate(renewal)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.post("/<renewal_id>/remind")
def send_reminder(renewal_id: str):
    """Send reminder for a pending renewal."""
    service = _service()
    
    try:
        renewal_uuid = _parse_uuid(renewal_id)
        # Optional reminder data
        data = request.get_json() or {}
        
        renewal = service.send_reminder(renewal_uuid)
        
        # TODO: Integrate with notification service
        return jsonify({
            "message": "Reminder sent successfully",
            "renewal_id": str(renewal.id),
            "reminder_sent_at": renewal.reminder_sent_at.isoformat() if renewal.reminder_sent_at else None,
        }), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.post("/expire-old")
def expire_old_renewals():
    """Expire pending renewals past expiration date (batch operation)."""
    service = _service()
    
    try:
        expired_renewals = service.expire_old_renewals()
        
        return jsonify({
            "message": f"Expired {len(expired_renewals)} renewals",
            "expired_count": len(expired_renewals),
            "renewal_ids": [str(r.id) for r in expired_renewals],
        }), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.get("/stats/<int:renewal_year>")
def get_renewal_stats(renewal_year: int):
    """Get renewal statistics for a specific year."""
    service = _service()
    
    try:
        stats = service.get_renewal_stats(renewal_year)
        
        response = RenewalStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@renewals_bp.get("/projection/<int:renewal_year>")
def get_renewal_projection(renewal_year: int):
    """Get renewal projection for a specific year."""
    service = _service()
    
    try:
        # Get stats and build projection
        stats = service.get_renewal_stats(renewal_year)
        
        # Calculate projections
        total_students = stats.get("total_sent", 0)
        confirmed = stats.get("confirmed_count", 0)
        pending = stats.get("pending_count", 0)
        declined = stats.get("declined_count", 0)
        confirmed_revenue = stats.get("confirmed_revenue", 0)
        pending_revenue = stats.get("pending_revenue", 0)
        
        # Best case: all pending confirm
        projected_best = confirmed_revenue + pending_revenue
        
        # Realistic: 50% of pending confirm
        projected_realistic = confirmed_revenue + (pending_revenue * 0.5)
        
        # Worst case: no more confirmations
        projected_worst = confirmed_revenue
        
        # Churn rate
        churn_rate = (declined / total_students * 100) if total_students > 0 else 0
        
        projection = RenewalProjection(
            renewal_year=renewal_year,
            total_students_active=total_students,
            expected_renewals=total_students,
            confirmed_renewals=confirmed,
            pending_renewals=pending,
            declined_renewals=declined,
            projected_revenue_best=projected_best,
            projected_revenue_realistic=projected_realistic,
            projected_revenue_worst=projected_worst,
            confirmed_revenue=confirmed_revenue,
            churn_rate=churn_rate,
        )
        
        return jsonify(projection.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
