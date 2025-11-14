"""REST endpoints for waitlist management."""

from __future__ import annotations

from datetime import datetime, time
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.waitlist import (
    WaitlistEntryCreate,
    WaitlistEntryUpdate,
    WaitlistEntryResponse,
    WaitlistEntryWithDetails,
    WaitlistEntryListResponse,
    WaitlistMarkAvailableRequest,
    WaitlistConvertRequest,
    WaitlistConvertResponse,
    WaitlistAvailableSlotsResponse,
    WaitlistAvailableSlot,
    WaitlistStats,
)
from solmaior_backend.services.waitlist_service import WaitlistService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

waitlist_bp = Blueprint("waitlist", __name__, url_prefix="/waitlist")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> WaitlistService:
    """Get waitlist service instance."""
    return WaitlistService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


@waitlist_bp.get("/")
def list_waitlist_entries():
    """List waitlist entries with filters."""
    service = _service()
    
    try:
        course_id = request.args.get("course_id")
        status = request.args.get("status")
        student_id = request.args.get("student_id")
        order_by_priority = request.args.get("order_by_priority", "true").lower() == "true"
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        entries, total = service.list_waitlist_entries(
            course_id=_parse_uuid(course_id),
            status=status,
            student_id=_parse_uuid(student_id),
            order_by_priority=order_by_priority,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = WaitlistEntryListResponse(
            items=[WaitlistEntryResponse.model_validate(e) for e in entries],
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


@waitlist_bp.post("/")
def add_to_waitlist():
    """Add a student to the waitlist."""
    service = _service()
    
    try:
        data = WaitlistEntryCreate(**request.get_json())
        
        entry = service.add_to_waitlist(
            student_id=data.student_id,
            course_id=data.course_id,
            preferred_teacher_id=data.preferred_teacher_id,
            preferred_day=data.preferred_day,
            preferred_time=data.preferred_time,
            preferred_duration=data.preferred_duration,
            priority_override=data.priority if data.priority != 0 else None,
            notes=data.notes,
        )
        
        response = WaitlistEntryResponse.model_validate(entry)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.get("/<entry_id>")
def get_waitlist_entry(entry_id: str):
    """Get a waitlist entry by ID."""
    service = _service()
    
    try:
        entry_uuid = _parse_uuid(entry_id)
        entry = service.get_waitlist_entry(entry_uuid)
        
        response = WaitlistEntryResponse.model_validate(entry)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.put("/<entry_id>")
def update_waitlist_entry(entry_id: str):
    """Update a waitlist entry."""
    service = _service()
    
    try:
        entry_uuid = _parse_uuid(entry_id)
        data = WaitlistEntryUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        entry = service.update_waitlist_entry(entry_uuid, **updates)
        
        response = WaitlistEntryResponse.model_validate(entry)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.post("/<entry_id>/mark-available")
def mark_as_available(entry_id: str):
    """Mark a waitlist entry as available (when a slot opens)."""
    service = _service()
    
    try:
        entry_uuid = _parse_uuid(entry_id)
        data = WaitlistMarkAvailableRequest(**request.get_json())
        
        entry = service.mark_as_available(
            entry_uuid,
            available_slot_id=data.available_slot_id,
            notes=data.notes,
        )
        
        response = WaitlistEntryResponse.model_validate(entry)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.post("/<entry_id>/convert")
def convert_to_enrollment(entry_id: str):
    """Convert a waitlist entry to enrollment (MANUAL - requires admin/secretary)."""
    service = _service()
    
    try:
        entry_uuid = _parse_uuid(entry_id)
        data = WaitlistConvertRequest(**request.get_json())
        
        # Get converted_by from auth context (for now, required in request)
        # TODO: Extract from JWT token
        converted_by_id = request.get_json().get("converted_by_id")
        if not converted_by_id:
            return jsonify({"detail": "converted_by_id is required"}), 400
        
        entry = service.convert_to_enrollment(
            entry_uuid,
            converted_by_id=_parse_uuid(converted_by_id),
            lesson_id=data.lesson_id,
        )
        
        response = WaitlistConvertResponse(
            success=True,
            message="Waitlist entry converted to enrollment successfully",
            enrollment_id=entry.id,  # This would be the enrollment_id in real impl
            contract_id=data.contract_id if hasattr(data, 'contract_id') else None,
            lesson_id=entry.available_slot_id,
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


@waitlist_bp.post("/<entry_id>/cancel")
def cancel_waitlist_entry(entry_id: str):
    """Cancel a waitlist entry."""
    service = _service()
    
    try:
        entry_uuid = _parse_uuid(entry_id)
        data = request.get_json() or {}
        reason = data.get("reason")
        
        entry = service.cancel_waitlist_entry(entry_uuid, reason=reason)
        
        response = WaitlistEntryResponse.model_validate(entry)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.post("/expire-old")
def expire_old_entries():
    """Expire waitlist entries older than 90 days (batch operation)."""
    service = _service()
    
    try:
        expired_entries = service.expire_old_entries()
        
        return jsonify({
            "message": f"Expired {len(expired_entries)} waitlist entries",
            "expired_count": len(expired_entries),
            "entry_ids": [str(e.id) for e in expired_entries],
        }), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.get("/available-slots/<course_id>")
def find_available_slots(course_id: str):
    """Find available lesson slots for a course."""
    service = _service()
    
    try:
        course_uuid = _parse_uuid(course_id)
        preferred_day = request.args.get("preferred_day")
        preferred_time_str = request.args.get("preferred_time")
        preferred_teacher_id = request.args.get("preferred_teacher_id")
        limit = int(request.args.get("limit", 10))
        
        # Parse time if provided
        preferred_time = None
        if preferred_time_str:
            # Expected format: HH:MM
            hour, minute = map(int, preferred_time_str.split(":"))
            preferred_time = time(hour, minute)
        
        lessons = service.find_available_slots(
            course_id=course_uuid,
            preferred_day=int(preferred_day) if preferred_day else None,
            preferred_time=preferred_time,
            preferred_teacher_id=_parse_uuid(preferred_teacher_id),
            limit=limit,
        )
        
        # Convert lessons to available slots format
        # TODO: Get actual course name
        slots = []
        for lesson in lessons:
            slot = WaitlistAvailableSlot(
                lesson_id=lesson.id,
                teacher_id=lesson.teacher_id,
                teacher_name="Teacher Name",  # TODO: Get from DB
                room_id=lesson.room_id,
                room_name="Room Name",  # TODO: Get from DB
                date=lesson.date,
                start_time=lesson.start_time,
                end_time=lesson.end_time,
                duration=(lesson.end_time.hour * 60 + lesson.end_time.minute) - 
                        (lesson.start_time.hour * 60 + lesson.start_time.minute),
                capacity_remaining=5,  # TODO: Calculate from DB
            )
            slots.append(slot)
        
        response = WaitlistAvailableSlotsResponse(
            slots=slots,
            total=len(slots),
            course_id=course_uuid,
            course_name="Course Name",  # TODO: Get from DB
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.get("/stats")
def get_waitlist_stats():
    """Get waitlist statistics."""
    service = _service()

    try:
        course_id = request.args.get("course_id")

        stats = service.get_waitlist_stats(
            course_id=_parse_uuid(course_id) if course_id else None
        )

        response = WaitlistStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.post("/update-priorities")
def update_priorities():
    """Manually trigger priority recalculation for all active waitlist entries."""
    service = _service()

    try:
        updated_entries = service.update_priorities_batch()

        return jsonify({
            "message": f"Updated priorities for {len(updated_entries)} waitlist entries",
            "updated_count": len(updated_entries),
            "entry_ids": [str(e.id) for e in updated_entries],
        }), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@waitlist_bp.get("/<entry_id>/priority-breakdown")
def get_priority_breakdown(entry_id: str):
    """Get detailed priority calculation breakdown for a waitlist entry."""
    service = _service()

    try:
        entry_uuid = _parse_uuid(entry_id)
        entry = service.get_waitlist_entry(entry_uuid)

        # Calculate current priority components
        wait_days = (datetime.utcnow() - entry.requested_at).days
        wait_score = min(100, int(wait_days * 2))

        payment_score = service._calculate_payment_history_score(entry.student_id)
        demand_score = service._calculate_course_demand_score(entry.course_id)

        total_priority = wait_score + payment_score + demand_score

        breakdown = {
            "entry_id": str(entry.id),
            "current_priority": entry.priority,
            "calculated_priority": total_priority,
            "breakdown": {
                "waiting_time": {
                    "days_waiting": wait_days,
                    "score": wait_score,
                    "max_score": 100,
                    "calculation": f"min(100, days_waiting * 2)"
                },
                "payment_history": {
                    "score": payment_score,
                    "max_score": 50,
                    "calculation": "Based on on-time payment percentage over last 12 months"
                },
                "course_demand": {
                    "score": demand_score,
                    "max_score": 50,
                    "calculation": "Based on number of waiting students for this course"
                }
            },
            "last_updated": entry.updated_at.isoformat() if entry.updated_at else None
        }

        return jsonify(breakdown), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
