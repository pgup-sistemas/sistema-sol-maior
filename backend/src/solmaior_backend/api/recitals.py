"""REST endpoints for recitals and participants."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.recitals import (
    RecitalCreate,
    RecitalUpdate,
    RecitalResponse,
    RecitalWithParticipants,
    RecitalListResponse,
    RecitalParticipantCreate,
    RecitalParticipantUpdate,
    RecitalParticipantResponse,
    RecitalRegisterRequest,
    RecitalRegisterResponse,
    RecitalStats,
    RecitalCapacityInfo,
    RecitalWaitlistEntry,
    RecitalWaitlistResponse,
)
from solmaior_backend.services.recital_service import RecitalService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

recitals_bp = Blueprint("recitals", __name__, url_prefix="/recitals")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> RecitalService:
    """Get recital service instance."""
    return RecitalService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


# ===== RECITAL ENDPOINTS =====

@recitals_bp.get("/")
def list_recitals():
    """List recitals with filters."""
    service = _service()
    
    try:
        status = request.args.get("status")
        upcoming_only = request.args.get("upcoming_only", "false").lower() == "true"
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        recitals, total = service.list_recitals(
            status=status,
            upcoming_only=upcoming_only,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = RecitalListResponse(
            items=[RecitalResponse.model_validate(r) for r in recitals],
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


@recitals_bp.post("/")
def create_recital():
    """Create a new recital."""
    service = _service()
    
    try:
        data = RecitalCreate(**request.get_json())
        
        # Get created_by from request (should come from auth context)
        created_by_id = request.get_json().get("created_by_id")
        if not created_by_id:
            return jsonify({"detail": "created_by_id is required"}), 400
        
        recital = service.create_recital(
            title=data.title,
            date=data.date,
            location=data.location,
            created_by_id=_parse_uuid(created_by_id),
            description=data.description,
            address=data.address,
            recital_type=data.type,
            capacity=data.capacity,
            base_fee=data.base_fee,
            registration_deadline=data.registration_deadline,
            poster_url=data.poster_url,
            program_pdf_url=data.program_pdf_url,
        )
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.get("/<recital_id>")
def get_recital(recital_id: str):
    """Get a recital by ID with participants."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        recital = service.get_recital(recital_uuid)
        
        # Get participants
        participants = service.list_participants(recital_uuid)
        
        response = RecitalWithParticipants.model_validate(recital)
        response.participants = [RecitalParticipantResponse.model_validate(p) for p in participants]
        response.participants_count = len(participants)
        response.confirmed_count = sum(1 for p in participants if p.confirmation_status == "confirmed")
        response.pending_count = sum(1 for p in participants if p.confirmation_status == "invited")
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.put("/<recital_id>")
def update_recital(recital_id: str):
    """Update a recital."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        data = RecitalUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        recital = service.update_recital(recital_uuid, **updates)
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/<recital_id>/publish")
def publish_recital(recital_id: str):
    """Publish a draft recital."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        recital = service.publish_recital(recital_uuid)
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/<recital_id>/open-registrations")
def open_registrations(recital_id: str):
    """Open registrations for a recital."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        recital = service.open_registrations(recital_uuid)
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/<recital_id>/close-registrations")
def close_registrations(recital_id: str):
    """Close registrations for a recital."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        recital = service.close_registrations(recital_uuid)
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/<recital_id>/complete")
def complete_recital(recital_id: str):
    """Mark recital as completed."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        recital = service.complete_recital(recital_uuid)
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/<recital_id>/cancel")
def cancel_recital(recital_id: str):
    """Cancel a recital."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        recital = service.cancel_recital(recital_uuid)
        
        response = RecitalResponse.model_validate(recital)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


# ===== PARTICIPANT ENDPOINTS =====

@recitals_bp.post("/<recital_id>/register")
def register_participant(recital_id: str):
    """Register a student as participant or add to waitlist."""
    service = _service()

    try:
        recital_uuid = _parse_uuid(recital_id)
        data = RecitalRegisterRequest(**request.get_json())

        result = service.register_participant(
            recital_id=recital_uuid,
            student_id=data.student_id,
            guardian_id=data.guardian_id,
            performance_type=data.performance_type,
            piece_title=data.piece_title,
            piece_composer=data.piece_composer,
            notes=data.notes,
        )

        # Get recital info for response
        recital = service.get_recital(recital_uuid)

        # Check if result is a participant or waitlist entry
        from solmaior_backend.db.models.extended import RecitalParticipant, RecitalWaitlist

        if isinstance(result, RecitalParticipant):
            payment_required = recital.base_fee > 0 or result.additional_fee > 0
            payment_amount = recital.base_fee + result.additional_fee

            response = RecitalRegisterResponse(
                success=True,
                message="Student registered successfully as participant",
                participant_id=result.id,
                payment_required=payment_required,
                payment_amount=payment_amount if payment_required else None,
            )
        elif isinstance(result, RecitalWaitlist):
            response = RecitalRegisterResponse(
                success=True,
                message="Student added to waitlist - recital is at full capacity",
                participant_id=None,
                payment_required=False,
                payment_amount=None,
            )
        else:
            raise ValidationError("Unexpected registration result")

        return jsonify(response.model_dump(mode="json")), 201

    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.get("/<recital_id>/participants")
def list_participants(recital_id: str):
    """List participants for a recital."""
    service = _service()
    
    try:
        recital_uuid = _parse_uuid(recital_id)
        confirmation_status = request.args.get("confirmation_status")
        
        participants = service.list_participants(
            recital_id=recital_uuid,
            confirmation_status=confirmation_status,
        )
        
        response = [RecitalParticipantResponse.model_validate(p) for p in participants]
        return jsonify(response), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.put("/participants/<participant_id>")
def update_participant(participant_id: str):
    """Update a participant."""
    service = _service()
    
    try:
        participant_uuid = _parse_uuid(participant_id)
        data = RecitalParticipantUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        participant = service.update_participant(participant_uuid, **updates)
        
        response = RecitalParticipantResponse.model_validate(participant)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/participants/<participant_id>/confirm")
def confirm_participant(participant_id: str):
    """Confirm a participant."""
    service = _service()
    
    try:
        participant_uuid = _parse_uuid(participant_id)
        participant = service.confirm_participant(participant_uuid)
        
        response = RecitalParticipantResponse.model_validate(participant)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/participants/<participant_id>/decline")
def decline_participant(participant_id: str):
    """Decline a participant."""
    service = _service()
    
    try:
        participant_uuid = _parse_uuid(participant_id)
        participant = service.decline_participant(participant_uuid)
        
        response = RecitalParticipantResponse.model_validate(participant)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/participants/<participant_id>/mark-paid")
def mark_participant_paid(participant_id: str):
    """Mark participant payment as paid."""
    service = _service()
    
    try:
        participant_uuid = _parse_uuid(participant_id)
        data = request.get_json() or {}
        payment_id = data.get("payment_id")
        
        participant = service.mark_payment_paid(
            participant_uuid,
            payment_id=_parse_uuid(payment_id) if payment_id else None,
        )
        
        response = RecitalParticipantResponse.model_validate(participant)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.get("/stats")
def get_recital_stats():
    """Get recital statistics."""
    service = _service()

    try:
        stats = service.get_recital_stats()

        response = RecitalStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


# ===== CAPACITY AND WAITLIST ENDPOINTS =====

@recitals_bp.get("/<recital_id>/capacity")
def get_recital_capacity(recital_id: str):
    """Get capacity information for a recital."""
    service = _service()

    try:
        recital_uuid = _parse_uuid(recital_id)
        capacity_info = service.get_recital_capacity_info(recital_uuid)

        response = RecitalCapacityInfo(**capacity_info)
        return jsonify(response.model_dump(mode="json")), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.get("/<recital_id>/waitlist")
def get_recital_waitlist(recital_id: str):
    """Get waitlist entries for a recital."""
    service = _service()

    try:
        recital_uuid = _parse_uuid(recital_id)
        waitlist_entries = service.get_waitlist_entries(recital_uuid)

        response = RecitalWaitlistResponse(
            entries=[RecitalWaitlistEntry.model_validate(entry) for entry in waitlist_entries],
            total=len(waitlist_entries),
            recital_id=recital_uuid
        )
        return jsonify(response.model_dump(mode="json")), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/waitlist/<waitlist_entry_id>/convert")
def convert_waitlist_entry(waitlist_entry_id: str):
    """Convert a waitlist entry to a participant."""
    service = _service()

    try:
        entry_uuid = _parse_uuid(waitlist_entry_id)
        data = request.get_json() or {}
        converted_by_id = data.get("converted_by_id")

        participant = service.convert_waitlist_to_participant(
            waitlist_entry_id=entry_uuid,
            converted_by_id=_parse_uuid(converted_by_id) if converted_by_id else None
        )

        response = RecitalParticipantResponse.model_validate(participant)
        return jsonify(response.model_dump(mode="json")), 201

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.delete("/waitlist/<waitlist_entry_id>")
def remove_waitlist_entry(waitlist_entry_id: str):
    """Remove an entry from the waitlist."""
    service = _service()

    try:
        entry_uuid = _parse_uuid(waitlist_entry_id)
        data = request.get_json() or {}
        reason = data.get("reason")

        waitlist_entry = service.remove_from_waitlist(entry_uuid, reason)

        response = RecitalWaitlistEntry.model_validate(waitlist_entry)
        return jsonify(response.model_dump(mode="json")), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@recitals_bp.post("/<recital_id>/process-waitlist")
def process_waitlist(recital_id: str):
    """Process waitlist entries when capacity becomes available."""
    service = _service()

    try:
        recital_uuid = _parse_uuid(recital_id)
        data = request.get_json() or {}
        spots_available = data.get("spots_available", 1)

        converted_participants = service.process_waitlist_for_capacity(recital_uuid, spots_available)

        response = [RecitalParticipantResponse.model_validate(p) for p in converted_participants]
        return jsonify({
            "converted_participants": response,
            "count": len(response)
        }), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
