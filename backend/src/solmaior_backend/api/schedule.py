"""Schedule API endpoints following SolMaior SPEC."""

from __future__ import annotations

from datetime import datetime

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from marshmallow import ValidationError

from solmaior_backend.extensions import db
from solmaior_backend.utils.dates import parse_iso_datetime
from solmaior_backend.api.schemas.schedule import (
    CalendarEventCreate,
    CalendarEventUpdate,
    CalendarEventResponse,
    CalendarEventSearchRequest,
    AvailabilityCreate,
    AvailabilityUpdate,
    AvailabilityResponse,
    BookingCreate,
    BookingUpdate,
    BookingResponse,
    AvailabilitySearchRequest,
    BookingSearchRequest,
    BulkBookingCreate,
    ScheduleStats,
    SchedulingConflict,
)
from solmaior_backend.services.schedule import (
    CalendarEventService, AvailabilityService, BookingService,
    ScheduleCombinedService
)
from solmaior_backend.middleware.tenant import get_current_tenant_id
from solmaior_backend.services.base import ValidationError as ServiceValidationError


schedule_bp = Blueprint("schedule", __name__, url_prefix="/schedule")


def get_schedule_service():
    """Get schedule service instance."""
    session = db.session
    return {
        "calendar": CalendarEventService(session),
        "availability": AvailabilityService(session),
        "booking": BookingService(session),
        "combined": ScheduleCombinedService(session),
    }


# Calendar Events Endpoints
@schedule_bp.route("/calendar/events", methods=["GET"])
@jwt_required()
def get_calendar_events():
    """Get calendar events with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        search_data = {
            "query": request.args.get("query"),
            "teacher_id": request.args.get("teacher_id"),
            "student_id": request.args.get("student_id"),
            "course_id": request.args.get("course_id"),
            "event_type": request.args.get("event_type"),
            "status": request.args.get("status"),
            "date_from": request.args.get("date_from"),
            "date_to": request.args.get("date_to"),
            "room_id": request.args.get("room_id"),
            "page": int(request.args.get("page", 1)),
            "page_size": int(request.args.get("page_size", 20)),
        }

        filtered_payload = {k: v for k, v in search_data.items() if v is not None}

        # parse datetime strings if provided
        if "date_from" in filtered_payload:
            filtered_payload["date_from"] = parse_iso_datetime(filtered_payload["date_from"])
        if "date_to" in filtered_payload:
            filtered_payload["date_to"] = parse_iso_datetime(filtered_payload["date_to"])

        search_request = CalendarEventSearchRequest(**filtered_payload)
        events, total = services["calendar"].search_calendar_events(search_request, tenant_id)

        return jsonify({
            "events": [CalendarEventResponse.from_orm(event).dict() for event in events],
            "pagination": {
                "page": search_request.page,
                "page_size": search_request.page_size,
                "total": total,
                "pages": (total + search_request.page_size - 1) // search_request.page_size,
            },
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting calendar events: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/calendar/events", methods=["POST"])
@jwt_required()
def create_calendar_event():
    """Create a new calendar event."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()

        event_data = CalendarEventCreate(**request.json)
        event = services["calendar"].create_calendar_event(event_data, tenant_id, user_id)
        
        return jsonify(CalendarEventResponse.from_orm(event).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except IntegrityError:
        return jsonify({'error': 'Data integrity error'}), 409
    except Exception as e:
        current_app.logger.error(f"Error creating calendar event: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/calendar/events/<uuid:event_id>", methods=["GET"])
@jwt_required()
def get_calendar_event(event_id):
    """Get calendar event by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()

        event = services["calendar"].get_calendar_event_by_id(event_id, tenant_id)
        if not event:
            return jsonify({'error': 'Event not found'}), 404
            
        return jsonify(CalendarEventResponse.from_orm(event).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting calendar event: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/calendar/events/<uuid:event_id>", methods=["PUT"])
@jwt_required()
def update_calendar_event(event_id):
    """Update calendar event."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()

        update_data = CalendarEventUpdate(**request.json)
        event = services["calendar"].update_calendar_event(
            event_id,
            update_data.dict(exclude_unset=True),
            tenant_id,
        )
        
        if not event:
            return jsonify({'error': 'Event not found'}), 404
            
        return jsonify(CalendarEventResponse.from_orm(event).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating calendar event: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/calendar/events/<uuid:event_id>", methods=["DELETE"])
@jwt_required()
def delete_calendar_event(event_id):
    """Delete calendar event."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()

        success = services["calendar"].delete_calendar_event(event_id, tenant_id)
        if not success:
            return jsonify({'error': 'Event not found'}), 404
            
        return jsonify({'message': 'Event deleted successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error deleting calendar event: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/calendar/events/<uuid:event_id>/conflicts", methods=["GET"])
@jwt_required()
def check_event_conflicts(event_id):
    """Check for conflicts with calendar event."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()

        conflicts = services["calendar"].check_event_conflicts(event_id, tenant_id)

        if isinstance(conflicts, SchedulingConflict):
            response_payload = conflicts.dict()
            response_payload["event_id"] = str(event_id)
        else:
            response_payload = {
                "event_id": str(event_id),
                "has_conflicts": bool(conflicts),
                "conflicts": conflicts or [],
            }

        return jsonify(response_payload)
        
    except Exception as e:
        current_app.logger.error(f"Error checking event conflicts: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Availability Endpoints
@schedule_bp.route("/availability", methods=["GET"])
@jwt_required()
def get_availability():
    """Get availability records with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        search_data = {
            'teacher_id': request.args.get('teacher_id'),
            'room_id': request.args.get('room_id'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'is_available': request.args.get('is_available', type=lambda v: v.lower() == 'true'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = AvailabilitySearchRequest(**search_data)
        availability, total = services['availability'].search_availability(search_request, tenant_id)
        
        return jsonify({
            'availability': [AvailabilityResponse.from_orm(avail).dict() for avail in availability],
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
        current_app.logger.error(f"Error getting availability: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/availability", methods=["POST"])
@jwt_required()
def create_availability():
    """Create new availability record."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        availability_data = AvailabilityCreate(**request.json)
        availability = services['availability'].create_availability(availability_data, tenant_id, user_id)
        
        return jsonify(AvailabilityResponse.from_orm(availability).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating availability: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/availability/<uuid:availability_id>", methods=["PUT"])
@jwt_required()
def update_availability(availability_id):
    """Update availability record."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        update_data = AvailabilityUpdate(**request.json)
        availability = services['availability'].update_availability(availability_id, update_data.dict(), user_id)
        
        if not availability:
            return jsonify({'error': 'Availability not found'}), 404
            
        return jsonify(AvailabilityResponse.from_orm(availability).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating availability: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/availability/<uuid:availability_id>", methods=["DELETE"])
@jwt_required()
def delete_availability(availability_id):
    """Delete availability record."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        success = services['availability'].delete_availability(availability_id, tenant_id)
        if not success:
            return jsonify({'error': 'Availability not found'}), 404
            
        return jsonify({'message': 'Availability deleted successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error deleting availability: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/availability/bulk", methods=["POST"])
@jwt_required()
def create_bulk_availability():
    """Create multiple availability records."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        availability_list = request.json.get('availability', [])
        created_availability = services['availability'].create_bulk_availability(availability_list, tenant_id, user_id)
        
        return jsonify({
            'created': [AvailabilityResponse.from_orm(avail).dict() for avail in created_availability],
            'count': len(created_availability)
        }), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating bulk availability: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Bookings Endpoints
@schedule_bp.route("/bookings", methods=["GET"])
@jwt_required()
def get_bookings():
    """Get bookings with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        search_data = {
            'query': request.args.get('query'),
            'student_id': request.args.get('student_id'),
            'teacher_id': request.args.get('teacher_id'),
            'room_id': request.args.get('room_id'),
            'course_id': request.args.get('course_id'),
            'status': request.args.get('status'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = BookingSearchRequest(**search_data)
        bookings, total = services['booking'].search_bookings(search_request, tenant_id)
        
        return jsonify({
            'bookings': [BookingResponse.from_orm(booking).dict() for booking in bookings],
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
        current_app.logger.error(f"Error getting bookings: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/bookings", methods=["POST"])
@jwt_required()
def create_booking():
    """Create new booking."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        booking_data = BookingCreate(**request.json)
        booking = services['booking'].create_booking(booking_data, tenant_id, user_id)
        
        return jsonify(BookingResponse.from_orm(booking).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating booking: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/bookings/<uuid:booking_id>", methods=["GET"])
@jwt_required()
def get_booking(booking_id):
    """Get booking by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        booking = services['booking'].get_booking_by_id(booking_id, tenant_id)
        if not booking:
            return jsonify({'error': 'Booking not found'}), 404
            
        return jsonify(BookingResponse.from_orm(booking).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting booking: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/bookings/<uuid:booking_id>", methods=["PUT"])
@jwt_required()
def update_booking(booking_id):
    """Update booking."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        update_data = BookingUpdate(**request.json)
        booking = services['booking'].update_booking(booking_id, update_data.dict(), user_id)
        
        if not booking:
            return jsonify({'error': 'Booking not found'}), 404
            
        return jsonify(BookingResponse.from_orm(booking).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating booking: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/bookings/<uuid:booking_id>/confirm", methods=["POST"])
@jwt_required()
def confirm_booking(booking_id):
    """Confirm booking."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        booking = services['booking'].confirm_booking(booking_id, user_id)
        if not booking:
            return jsonify({'error': 'Booking not found'}), 404
            
        return jsonify(BookingResponse.from_orm(booking).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error confirming booking: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/bookings/<uuid:booking_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_booking(booking_id):
    """Cancel booking."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        cancel_data = request.json or {}
        reason = cancel_data.get('reason')
        
        booking = services['booking'].cancel_booking(booking_id, user_id, reason)
        if not booking:
            return jsonify({'error': 'Booking not found'}), 404
            
        return jsonify(BookingResponse.from_orm(booking).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error canceling booking: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/bookings/bulk", methods=["POST"])
@jwt_required()
def create_bulk_bookings():
    """Create multiple bookings."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_schedule_service()
        
        bulk_data = BulkBookingCreate(**request.json)
        created_bookings = services['booking'].create_bulk_bookings(bulk_data.bookings, tenant_id, user_id)
        
        return jsonify({
            'created': [BookingResponse.from_orm(booking).dict() for booking in created_bookings],
            'count': len(created_bookings)
        }), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating bulk bookings: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Analytics and Statistics Endpoints
@schedule_bp.route("/stats", methods=["GET"])
@jwt_required()
def get_schedule_stats():
    """Get schedule statistics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        stats = services['combined'].get_schedule_stats(tenant_id)
        
        return jsonify(ScheduleStats.from_orm(stats).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting schedule stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/analytics/occupancy", methods=["GET"])
@jwt_required()
def get_occupancy_analytics():
    """Get room and teacher occupancy analytics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        analytics = services['combined'].get_occupancy_analytics(tenant_id, date_from, date_to)
        
        return jsonify(analytics)
        
    except Exception as e:
        current_app.logger.error(f"Error getting occupancy analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/analytics/utilization", methods=["GET"])
@jwt_required()
def get_utilization_analytics():
    """Get resource utilization analytics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        resource_type = request.args.get('resource_type')  # 'room', 'teacher', 'course'
        
        analytics = services['combined'].get_utilization_analytics(tenant_id, resource_type, date_from, date_to)
        
        return jsonify(analytics)
        
    except Exception as e:
        current_app.logger.error(f"Error getting utilization analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Utility Endpoints
@schedule_bp.route("/time-slots/available", methods=["GET"])
@jwt_required()
def get_available_time_slots():
    """Get available time slots for booking."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        teacher_id = request.args.get('teacher_id')
        room_id = request.args.get('room_id')
        date = request.args.get('date')
        duration = int(request.args.get('duration', 60))  # minutes
        
        slots = services['combined'].get_available_time_slots(tenant_id, teacher_id, room_id, date, duration)
        
        return jsonify({
            'date': date,
            'teacher_id': teacher_id,
            'room_id': room_id,
            'duration_minutes': duration,
            'available_slots': slots
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting available time slots: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@schedule_bp.route("/conflicts/check", methods=["POST"])
@jwt_required()
def check_schedule_conflicts():
    """Check for schedule conflicts."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_schedule_service()
        
        conflict_data = request.json
        conflicts = services['combined'].check_schedule_conflicts(conflict_data, tenant_id)
        
        return jsonify({
            'conflicts': conflicts,
            'has_conflicts': len(conflicts) > 0
        })
        
    except Exception as e:
        current_app.logger.error(f"Error checking schedule conflicts: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


__all__ = ["schedule_bp"]
