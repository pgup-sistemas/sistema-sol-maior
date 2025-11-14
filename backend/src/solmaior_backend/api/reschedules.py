"""REST endpoints for lesson reschedules."""

from __future__ import annotations

from datetime import date, time
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.reschedules import (
    LessonRescheduleCreate,
    LessonRescheduleUpdate,
    LessonRescheduleResponse,
    LessonRescheduleListResponse,
    LessonRescheduleApproveRequest,
    LessonRescheduleDeclineRequest,
    LessonRescheduleApproveResponse,
    RescheduleStats,
    ConflictCheckRequest,
    ConflictCheckResponse,
    AlternativeSuggestionsRequest,
    AlternativeSuggestionsResponse,
)
from solmaior_backend.services.reschedule_service import RescheduleService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

reschedules_bp = Blueprint("reschedules", __name__, url_prefix="/reschedules")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> RescheduleService:
    """Get reschedule service instance."""
    return RescheduleService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


@reschedules_bp.get("/")
def list_reschedules():
    """List reschedule requests with filters."""
    service = _service()
    
    try:
        approval_status = request.args.get("approval_status")
        initiated_by = request.args.get("initiated_by")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        reschedules, total = service.list_reschedules(
            approval_status=approval_status,
            initiated_by=initiated_by,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = LessonRescheduleListResponse(
            items=[LessonRescheduleResponse.model_validate(r) for r in reschedules],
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


@reschedules_bp.post("/")
def create_reschedule_request():
    """Create a new reschedule request."""
    service = _service()
    
    try:
        data = LessonRescheduleCreate(**request.get_json())
        
        # Get requested_by from request (should come from auth context)
        requested_by_id = request.get_json().get("requested_by_id")
        if not requested_by_id:
            return jsonify({"detail": "requested_by_id is required"}), 400
        
        # Parse time if provided
        new_start_time = None
        new_end_time = None
        if data.new_start_time:
            new_start_time = data.new_start_time
        if data.new_end_time:
            new_end_time = data.new_end_time
        
        reschedule = service.create_reschedule_request(
            original_lesson_id=data.original_lesson_id,
            requested_by_id=_parse_uuid(requested_by_id),
            initiated_by=data.initiated_by,
            justification=data.justification,
            new_date=data.new_date,
            new_start_time=new_start_time,
            new_end_time=new_end_time,
            new_room_id=data.new_room_id,
            ticket_id=data.ticket_id,
        )
        
        response = LessonRescheduleResponse.model_validate(reschedule)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.get("/<reschedule_id>")
def get_reschedule(reschedule_id: str):
    """Get a reschedule request by ID."""
    service = _service()
    
    try:
        reschedule_uuid = _parse_uuid(reschedule_id)
        reschedule = service.get_reschedule(reschedule_uuid)
        
        response = LessonRescheduleResponse.model_validate(reschedule)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.put("/<reschedule_id>")
def update_reschedule(reschedule_id: str):
    """Update a reschedule request (only if pending)."""
    service = _service()
    
    try:
        reschedule_uuid = _parse_uuid(reschedule_id)
        data = LessonRescheduleUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        reschedule = service.update_reschedule(reschedule_uuid, **updates)
        
        response = LessonRescheduleResponse.model_validate(reschedule)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.post("/<reschedule_id>/approve")
def approve_reschedule(reschedule_id: str):
    """Approve a reschedule request."""
    service = _service()
    
    try:
        reschedule_uuid = _parse_uuid(reschedule_id)
        data = LessonRescheduleApproveRequest(**request.get_json())
        
        # Get approved_by from request (should come from auth context)
        approved_by_id = request.get_json().get("approved_by_id")
        if not approved_by_id:
            return jsonify({"detail": "approved_by_id is required"}), 400
        
        reschedule = service.approve_reschedule(
            reschedule_uuid,
            approved_by_id=_parse_uuid(approved_by_id),
            create_new_lesson=data.create_new_lesson,
            override_date=data.new_date,
            override_start_time=data.new_start_time,
            override_end_time=data.new_end_time,
            override_room_id=data.new_room_id,
            notes=data.notes,
        )
        
        response = LessonRescheduleApproveResponse(
            success=True,
            message="Reschedule request approved successfully",
            new_lesson_id=reschedule.new_lesson_id,
            original_lesson_cancelled=reschedule.new_lesson_id is not None,
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.post("/<reschedule_id>/decline")
def decline_reschedule(reschedule_id: str):
    """Decline a reschedule request."""
    service = _service()
    
    try:
        reschedule_uuid = _parse_uuid(reschedule_id)
        data = LessonRescheduleDeclineRequest(**request.get_json())
        
        # Get declined_by from request (should come from auth context)
        declined_by_id = request.get_json().get("declined_by_id")
        if not declined_by_id:
            return jsonify({"detail": "declined_by_id is required"}), 400
        
        reschedule = service.decline_reschedule(
            reschedule_uuid,
            declined_by_id=_parse_uuid(declined_by_id),
            reason_for_decline=data.reason_for_decline,
            offer_alternatives=data.alternative_dates,
        )
        
        response = LessonRescheduleResponse.model_validate(reschedule)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.get("/stats")
def get_reschedule_stats():
    """Get reschedule statistics."""
    service = _service()

    try:
        stats = service.get_reschedule_stats()

        response = RescheduleStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.post("/<lesson_id>/check-conflicts")
def check_reschedule_conflicts(lesson_id: str):
    """Check for conflicts when rescheduling a lesson."""
    service = _service()

    try:
        lesson_uuid = _parse_uuid(lesson_id)
        data = ConflictCheckRequest(**request.get_json())

        conflicts = service.check_reschedule_conflicts(
            original_lesson_id=lesson_uuid,
            new_date=data.new_date,
            new_start_time=data.new_start_time,
            new_end_time=data.new_end_time,
            new_room_id=data.new_room_id,
        )

        response = ConflictCheckResponse.model_validate(conflicts)
        return jsonify(response.model_dump(mode="json")), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@reschedules_bp.post("/<lesson_id>/suggest-alternatives")
def suggest_alternative_times(lesson_id: str):
    """Suggest alternative times for rescheduling a lesson."""
    service = _service()

    try:
        lesson_uuid = _parse_uuid(lesson_id)
        data = AlternativeSuggestionsRequest(**request.get_json())

        suggestions = service.suggest_alternative_times(
            original_lesson_id=lesson_uuid,
            preferred_date=data.preferred_date,
            days_ahead=data.days_ahead,
            max_suggestions=data.max_suggestions,
        )

        response = AlternativeSuggestionsResponse(
            suggestions=suggestions,
            total_found=len(suggestions)
        )
        return jsonify(response.model_dump(mode="json")), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
