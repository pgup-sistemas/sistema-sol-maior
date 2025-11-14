"""Tests for Schedule API endpoints aligned with extended CalendarEvent."""

from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import uuid

import pytest
from flask import Flask

from solmaior_backend.api.schedule import schedule_bp
from solmaior_backend.api.schemas.schedule import SchedulingConflict
from solmaior_backend.services.schedule import (
    CalendarEventService,
    AvailabilityService,
    BookingService,
)


@pytest.fixture
def schedule_app():
    """Create Flask app with schedule blueprints."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.config['JWT_SECRET_KEY'] = 'test_secret'
    app.config['JWT_TOKEN_LOCATION'] = ["headers"]

    # Initialize JWT
    from flask_jwt_extended import JWTManager
    jwt = JWTManager(app)

    # Register blueprints
    app.register_blueprint(schedule_bp, url_prefix="/api/schedule")

    return app


@pytest.fixture
def schedule_client(schedule_app):
    """Create test client for schedule API."""
    return schedule_app.test_client()


@pytest.fixture
def mock_schedule_services():
    """Mock schedule services and authentication helpers."""
    with patch("solmaior_backend.api.schedule.get_schedule_service") as mock_get, \
        patch("solmaior_backend.api.schedule.get_current_tenant_id", return_value=uuid.uuid4()) as tenant_patch, \
        patch("solmaior_backend.api.schedule.get_jwt_identity", return_value=str(uuid.uuid4())) as identity_patch, \
        patch("flask_jwt_extended.view_decorators.verify_jwt_in_request") as verify_jwt:
        mock_services = {
            "calendar": Mock(),
            "availability": Mock(),
            "booking": Mock(),
            "combined": Mock(),
        }
        mock_get.return_value = mock_services
        verify_jwt.return_value = None
        yield mock_services


class TestCalendarEventsAPI:
    """Test calendar events API endpoints."""
    
    def test_create_calendar_event_success(self, schedule_client, mock_schedule_services):
        """Test successful calendar event creation."""
        # Setup
        event_data = {
            'title': 'Test Event',
            'description': 'Test Description',
            'event_type': 'lesson',
            'start_time': '2024-01-15T10:00:00Z',
            'end_time': '2024-01-15T11:00:00Z',
            'teacher_id': '123e4567-e89b-12d3-a456-426614174000',
            'course_id': '123e4567-e89b-12d3-a456-426614174001'
        }
        
        mock_event = Mock()
        mock_event.id = uuid.UUID('123e4567-e89b-12d3-a456-426614174002')
        mock_event.title = event_data['title']
        mock_event.description = event_data['description']
        mock_event.event_type = event_data['event_type']
        mock_event.start_time = datetime.fromisoformat('2024-01-15T10:00:00+00:00')
        mock_event.end_time = datetime.fromisoformat('2024-01-15T11:00:00+00:00')
        mock_event.teacher_id = uuid.UUID(event_data['teacher_id'])
        mock_event.course_id = uuid.UUID(event_data['course_id'])
        mock_event.created_at = datetime.utcnow()
        mock_event.updated_at = datetime.utcnow()
        mock_event.school_id = uuid.UUID('123e4567-e89b-12d3-a456-426614174003')
        mock_event.student_id = None
        mock_event.room_id = None
        mock_event.color_hex = '#ffffff'
        mock_event.max_participants = 10
        mock_event.current_participants = 0
        mock_event.created_by_id = uuid.UUID('123e4567-e89b-12d3-a456-426614174004')
        mock_event.status = 'scheduled'
        mock_event.timezone = 'UTC'
        mock_event.location = 'Online'
        mock_event.is_all_day = False
        mock_event.is_recurring = False
        mock_event.recurrence_type = 'none'
        mock_event.recurrence_pattern = ''
        mock_event.recurrence_end_date = None
        
        mock_schedule_services['calendar'].create_calendar_event.return_value = mock_event
        
        # Execute
        response = schedule_client.post(
            '/api/schedule/calendar/events',
            json=event_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['title'] == event_data['title']
        assert data['event_type'] == event_data['event_type']
        
        mock_schedule_services['calendar'].create_calendar_event.assert_called_once()
    
    def test_get_calendar_events_success(self, schedule_client, mock_schedule_services):
        """Test successful calendar events retrieval."""
        # Setup
        mock_events = [Mock(), Mock()]
        for i, event in enumerate(mock_events):
            event.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            event.title = f'Event {i}'
            event.event_type = 'lesson'
            event.start_time = datetime.utcnow() + timedelta(days=i)
            event.end_time = datetime.utcnow() + timedelta(days=i, hours=1)
            event.created_at = datetime.utcnow()
        
        mock_schedule_services['calendar'].search_calendar_events.return_value = (mock_events, 2)
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/calendar/events',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['events']) == 2
        assert data['pagination']['total'] == 2
        
        mock_schedule_services['calendar'].search_calendar_events.assert_called_once()
    
    def test_get_calendar_event_by_id_success(self, schedule_client, mock_schedule_services):
        """Test successful calendar event retrieval by ID."""
        # Setup
        event_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_event = Mock()
        mock_event.id = event_id
        mock_event.title = 'Test Event'
        mock_event.event_type = 'lesson'
        mock_event.start_time = datetime.utcnow()
        mock_event.end_time = datetime.utcnow() + timedelta(hours=1)
        mock_event.created_at = datetime.utcnow()
        
        mock_schedule_services['calendar'].get_calendar_event_by_id.return_value = mock_event
        
        # Execute
        response = schedule_client.get(
            f'/api/schedule/calendar/events/{event_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == event_id
        assert data['title'] == 'Test Event'
        
        mock_schedule_services['calendar'].get_calendar_event_by_id.assert_called_once_with(event_id)
    
    def test_update_calendar_event_success(self, schedule_client, mock_schedule_services):
        """Test successful calendar event update."""
        # Setup
        event_id = '123e4567-e89b-12d3-a456-426614174000'
        update_data = {
            'title': 'Updated Event',
            'description': 'Updated Description'
        }
        
        mock_event = Mock()
        mock_event.id = event_id
        mock_event.title = update_data['title']
        mock_event.description = update_data['description']
        mock_event.event_type = 'lesson'
        mock_event.start_time = datetime.utcnow()
        mock_event.end_time = datetime.utcnow() + timedelta(hours=1)
        mock_event.updated_at = datetime.utcnow()
        
        mock_schedule_services['calendar'].update_calendar_event.return_value = mock_event
        
        # Execute
        response = schedule_client.put(
            f'/api/schedule/calendar/events/{event_id}',
            json=update_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['title'] == update_data['title']
        assert data['description'] == update_data['description']
        
        mock_schedule_services['calendar'].update_calendar_event.assert_called_once()
    
    def test_delete_calendar_event_success(self, schedule_client, mock_schedule_services):
        """Test successful calendar event deletion."""
        # Setup
        event_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_schedule_services['calendar'].delete_calendar_event.return_value = True
        
        # Execute
        response = schedule_client.delete(
            f'/api/schedule/calendar/events/{event_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['message'] == 'Event deleted successfully'
        
        mock_schedule_services['calendar'].delete_calendar_event.assert_called_once()
    
    def test_get_calendar_event_conflicts_success(self, schedule_client, mock_schedule_services):
        """Test successful conflict detection."""
        # Setup
        conflict = SchedulingConflict(
            has_conflicts=True,
            conflicts=[
                {
                    "conflicting_event_id": '123e4567-e89b-12d3-a456-426614174001',
                    "conflict_type": 'teacher',
                    "conflict_description": 'Overlap',
                }
            ],
            suggested_alternatives=[],
        )

        mock_schedule_services['calendar'].check_event_conflicts.return_value = conflict

        # Execute
        response = schedule_client.get(
            f'/api/schedule/calendar/events/123e4567-e89b-12d3-a456-426614174000/conflicts',
            headers={'Authorization': 'Bearer valid_token'}
        )

        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['has_conflicts'] is True
        assert len(data['conflicts']) == 1
        
        mock_schedule_services['calendar'].check_event_conflicts.assert_called_once()


class TestAvailabilityAPI:
    """Test availability API endpoints."""
    
    def test_create_availability_success(self, schedule_client, mock_schedule_services):
        """Test successful availability creation."""
        # Setup
        availability_data = {
            'resource_type': 'teacher',
            'resource_id': '123e4567-e89b-12d3-a456-426614174000',
            'day_of_week': 1,  # Monday
            'start_time': '09:00:00',
            'end_time': '17:00:00',
            'is_available': True
        }
        
        mock_availability = Mock()
        mock_availability.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_availability.resource_type = availability_data['resource_type']
        mock_availability.resource_id = availability_data['resource_id']
        mock_availability.day_of_week = availability_data['day_of_week']
        mock_availability.start_time = '09:00:00'
        mock_availability.end_time = '17:00:00'
        mock_availability.is_available = availability_data['is_available']
        mock_availability.created_at = datetime.utcnow()
        
        mock_schedule_services['availability'].create_availability.return_value = mock_availability
        
        # Execute
        response = schedule_client.post(
            '/api/schedule/availability',
            json=availability_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['resource_type'] == availability_data['resource_type']
        assert data['day_of_week'] == availability_data['day_of_week']
        
        mock_schedule_services['availability'].create_availability.assert_called_once()
    
    def test_get_availability_success(self, schedule_client, mock_schedule_services):
        """Test successful availability retrieval."""
        # Setup
        mock_availabilities = [Mock(), Mock()]
        for i, availability in enumerate(mock_availabilities):
            availability.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            availability.resource_type = 'teacher'
            availability.resource_id = '123e4567-e89b-12d3-a456-426614174000'
            availability.day_of_week = i + 1
            availability.start_time = '09:00:00'
            availability.end_time = '17:00:00'
            availability.is_available = True
            availability.created_at = datetime.utcnow()
        
        mock_schedule_services['availability'].search_availability.return_value = (mock_availabilities, 2)
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/availability',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['availability']) == 2
        assert data['pagination']['total'] == 2
        
        mock_schedule_services['availability'].search_availability.assert_called_once()
    
    def test_get_availability_by_id_success(self, schedule_client, mock_schedule_services):
        """Test successful availability retrieval by ID."""
        # Setup
        availability_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_availability = Mock()
        mock_availability.id = availability_id
        mock_availability.resource_type = 'teacher'
        mock_availability.resource_id = '123e4567-e89b-12d3-a456-426614174001'
        mock_availability.day_of_week = 1
        mock_availability.start_time = '09:00:00'
        mock_availability.end_time = '17:00:00'
        mock_availability.is_available = True
        mock_availability.created_at = datetime.utcnow()
        
        mock_schedule_services['availability'].get_availability_by_id.return_value = mock_availability
        
        # Execute
        response = schedule_client.get(
            f'/api/schedule/availability/{availability_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == availability_id
        assert data['resource_type'] == 'teacher'
        
        mock_schedule_services['availability'].get_availability_by_id.assert_called_once_with(availability_id)


class TestBookingsAPI:
    """Test bookings API endpoints."""
    
    def test_create_booking_success(self, schedule_client, mock_schedule_services):
        """Test successful booking creation."""
        # Setup
        booking_data = {
            'booking_type': 'lesson',
            'title': 'Test Booking',
            'start_time': '2024-01-15T10:00:00Z',
            'end_time': '2024-01-15T11:00:00Z',
            'student_id': '123e4567-e89b-12d3-a456-426614174000',
            'teacher_id': '123e4567-e89b-12d3-a456-426614174001',
            'price': '100.00'
        }
        
        mock_booking = Mock()
        mock_booking.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_booking.booking_type = booking_data['booking_type']
        mock_booking.title = booking_data['title']
        mock_booking.start_time = datetime.fromisoformat('2024-01-15T10:00:00+00:00')
        mock_booking.end_time = datetime.fromisoformat('2024-01-15T11:00:00+00:00')
        mock_booking.student_id = booking_data['student_id']
        mock_booking.teacher_id = booking_data['teacher_id']
        mock_booking.status = 'pending'
        mock_booking.created_at = datetime.utcnow()
        
        mock_schedule_services['booking'].create_booking.return_value = mock_booking
        
        # Execute
        response = schedule_client.post(
            '/api/schedule/bookings',
            json=booking_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['booking_type'] == booking_data['booking_type']
        assert data['title'] == booking_data['title']
        assert data['status'] == 'pending'
        
        mock_schedule_services['booking'].create_booking.assert_called_once()
    
    def test_get_bookings_success(self, schedule_client, mock_schedule_services):
        """Test successful bookings retrieval."""
        # Setup
        mock_bookings = [Mock(), Mock()]
        for i, booking in enumerate(mock_bookings):
            booking.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            booking.booking_type = 'lesson'
            booking.title = f'Booking {i}'
            booking.status = 'confirmed'
            booking.start_time = datetime.utcnow() + timedelta(days=i)
            booking.end_time = datetime.utcnow() + timedelta(days=i, hours=1)
            booking.student_id = '123e4567-e89b-12d3-a456-426614174000'
            booking.teacher_id = '123e4567-e89b-12d3-a456-426614174001'
            booking.created_at = datetime.utcnow()
        
        mock_schedule_services['booking'].search_bookings.return_value = (mock_bookings, 2)
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/bookings',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['bookings']) == 2
        assert data['pagination']['total'] == 2
        
        mock_schedule_services['booking'].search_bookings.assert_called_once()
    
    def test_confirm_booking_success(self, schedule_client, mock_schedule_services):
        """Test successful booking confirmation."""
        # Setup
        booking_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_booking = Mock()
        mock_booking.id = booking_id
        mock_booking.status = 'confirmed'
        mock_booking.confirmed_at = datetime.utcnow()
        mock_booking.updated_at = datetime.utcnow()
        
        mock_schedule_services['booking'].confirm_booking.return_value = mock_booking
        
        # Execute
        response = schedule_client.post(
            f'/api/schedule/bookings/{booking_id}/confirm',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'confirmed'
        assert data['confirmed_at'] is not None
        
        mock_schedule_services['booking'].confirm_booking.assert_called_once_with(booking_id)
    
    def test_cancel_booking_success(self, schedule_client, mock_schedule_services):
        """Test successful booking cancellation."""
        # Setup
        booking_id = '123e4567-e89b-12d3-a456-426614174000'
        cancellation_data = {
            'reason': 'Student requested cancellation'
        }
        
        mock_booking = Mock()
        mock_booking.id = booking_id
        mock_booking.status = 'cancelled'
        mock_booking.cancellation_reason = cancellation_data['reason']
        mock_booking.cancelled_at = datetime.utcnow()
        mock_booking.updated_at = datetime.utcnow()
        
        mock_schedule_services['booking'].cancel_booking.return_value = mock_booking
        
        # Execute
        response = schedule_client.post(
            f'/api/schedule/bookings/{booking_id}/cancel',
            json=cancellation_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'cancelled'
        assert data['cancellation_reason'] == cancellation_data['reason']
        
        mock_schedule_services['booking'].cancel_booking.assert_called_once()


class TestScheduleAnalyticsAPI:
    """Test schedule analytics API endpoints."""
    
    def test_get_calendar_stats_success(self, schedule_client, mock_schedule_services):
        """Test successful calendar statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_events = 100
        mock_stats.events_by_type = {'lesson': 60, 'event': 20, 'meeting': 20}
        mock_stats.upcoming_events = 15
        mock_stats.events_this_month = 25
        
        mock_schedule_services['calendar'].get_calendar_stats.return_value = mock_stats
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/calendar/events/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_events'] == 100
        assert data['upcoming_events'] == 15
        
        mock_schedule_services['calendar'].get_calendar_stats.assert_called_once()
    
    def test_get_booking_stats_success(self, schedule_client, mock_schedule_services):
        """Test successful booking statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_bookings = 200
        mock_stats.bookings_by_status = {'pending': 10, 'confirmed': 150, 'cancelled': 30, 'completed': 10}
        mock_stats.bookings_this_month = 45
        mock_stats.revenue_this_month = 4500.00
        
        mock_schedule_services['booking'].get_booking_stats.return_value = mock_stats
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/bookings/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_bookings'] == 200
        assert data['bookings_this_month'] == 45
        
        mock_schedule_services['booking'].get_booking_stats.assert_called_once()
    
    def test_get_dashboard_summary_success(self, schedule_client, mock_schedule_services):
        """Test successful dashboard summary retrieval."""
        # Setup
        mock_summary = {
            'calendar_events': {
                'total': 100,
                'this_month': 25,
                'upcoming': 15
            },
            'bookings': {
                'total': 200,
                'this_month': 45,
                'pending': 10,
                'confirmed': 150
            },
            'availability': {
                'total_slots': 500,
                'available_slots': 300,
                'utilization_rate': 0.4
            }
        }
        
        mock_schedule_services['combined'].get_dashboard_summary.return_value = mock_summary
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/dashboard',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'calendar_events' in data
        assert 'bookings' in data
        assert 'availability' in data
        
        mock_schedule_services['combined'].get_dashboard_summary.assert_called_once()


class TestScheduleErrors:
    """Test schedule API error handling."""
    
    def test_create_calendar_event_validation_error(self, schedule_client, mock_schedule_services):
        """Test calendar event creation with validation error."""
        # Setup - invalid data
        event_data = {
            'title': '',  # Empty title should fail validation
            'event_type': 'invalid_type',  # Invalid event type
            'start_time': 'invalid-date'  # Invalid date format
        }
        
        # Execute
        response = schedule_client.post(
            '/api/schedule/calendar/events',
            json=event_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_get_calendar_event_not_found(self, schedule_client, mock_schedule_services):
        """Test getting non-existent calendar event."""
        # Setup
        event_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_schedule_services['calendar'].get_calendar_event_by_id.return_value = None
        
        # Execute
        response = schedule_client.get(
            f'/api/schedule/calendar/events/{event_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert 'not found' in data['error'].lower()
    
    def test_unauthorized_access(self, schedule_client):
        """Test unauthorized access to schedule endpoints."""
        # Execute
        response = schedule_client.get('/api/schedule/calendar/events')
        
        # Assert
        assert response.status_code == 401
    
    def test_service_error_handling(self, schedule_client, mock_schedule_services):
        """Test handling of service layer errors."""
        # Setup
        mock_schedule_services['calendar'].search_calendar_events.side_effect = Exception("Database error")
        
        # Execute
        response = schedule_client.get(
            '/api/schedule/calendar/events',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 500
        data = response.get_json()
        assert 'error' in data
