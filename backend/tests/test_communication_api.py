"""Tests for Communication API endpoints."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from flask import Flask

from solmaior_backend.api.communication import communication_bp
from solmaior_backend.api.schemas.communication import (
    TicketCreate, TicketUpdate, TicketSearchRequest,
    MessageCreate, MessageSearchRequest,
    NotificationCreate, NotificationSearchRequest,
    ConversationCreate, DirectMessageCreate
)
from solmaior_backend.services.communication import (
    TicketService, MessageService, NotificationService, ConversationService
)


@pytest.fixture
def communication_app():
    """Create Flask app with communication blueprint."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.register_blueprint(communication_bp)
    return app


@pytest.fixture
def communication_client(communication_app):
    """Create test client for communication API."""
    return communication_app.test_client()


@pytest.fixture
def mock_communication_services():
    """Mock communication services."""
    with patch('solmaior_backend.api.communication.get_communication_service') as mock_get:
        mock_services = {
            'ticket': Mock(spec=TicketService),
            'message': Mock(spec=MessageService),
            'notification': Mock(spec=NotificationService),
            'conversation': Mock(spec=ConversationService),
            'combined': Mock()
        }
        mock_get.return_value = mock_services
        yield mock_services


class TestTicketsAPI:
    """Test tickets API endpoints."""
    
    def test_create_ticket_success(self, communication_client, mock_communication_services):
        """Test successful ticket creation."""
        # Setup
        ticket_data = {
            'title': 'Test Ticket',
            'description': 'Test ticket description',
            'category': 'technical',
            'priority': 'medium',
            'customer_id': '123e4567-e89b-12d3-a456-426614174000',
            'customer_type': 'student',
            'customer_name': 'John Doe',
            'customer_email': 'john@example.com'
        }
        
        mock_ticket = Mock()
        mock_ticket.id = '123e4567-e89b-12d3-a456-426614174001'
        mock_ticket.ticket_number = 'TKT-2024-001'
        mock_ticket.title = ticket_data['title']
        mock_ticket.description = ticket_data['description']
        mock_ticket.category = ticket_data['category']
        mock_ticket.priority = ticket_data['priority']
        mock_ticket.status = 'open'
        mock_ticket.customer_name = ticket_data['customer_name']
        mock_ticket.customer_email = ticket_data['customer_email']
        mock_ticket.created_at = datetime.utcnow()
        
        mock_communication_services['ticket'].create_ticket.return_value = mock_ticket
        
        # Execute
        response = communication_client.post(
            '/api/communication/tickets',
            json=ticket_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['title'] == ticket_data['title']
        assert data['ticket_number'] == 'TKT-2024-001'
        assert data['status'] == 'open'
        
        mock_communication_services['ticket'].create_ticket.assert_called_once()
    
    def test_get_tickets_success(self, communication_client, mock_communication_services):
        """Test successful tickets retrieval."""
        # Setup
        mock_tickets = [Mock(), Mock()]
        for i, ticket in enumerate(mock_tickets):
            ticket.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            ticket.ticket_number = f'TKT-2024-00{i}'
            ticket.title = f'Ticket {i}'
            ticket.status = 'open'
            ticket.priority = 'medium'
            ticket.category = 'technical'
            ticket.customer_name = f'Customer {i}'
            ticket.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_communication_services['ticket'].search_tickets.return_value = (mock_tickets, 2)
        
        # Execute
        response = communication_client.get(
            '/api/communication/tickets',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['tickets']) == 2
        assert data['pagination']['total'] == 2
        
        mock_communication_services['ticket'].search_tickets.assert_called_once()
    
    def test_get_ticket_by_id_success(self, communication_client, mock_communication_services):
        """Test successful ticket retrieval by ID."""
        # Setup
        ticket_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_ticket = Mock()
        mock_ticket.id = ticket_id
        mock_ticket.ticket_number = 'TKT-2024-001'
        mock_ticket.title = 'Test Ticket'
        mock_ticket.description = 'Test description'
        mock_ticket.status = 'open'
        mock_ticket.priority = 'medium'
        mock_ticket.category = 'technical'
        mock_ticket.created_at = datetime.utcnow()
        
        mock_communication_services['ticket'].get_ticket_by_id.return_value = mock_ticket
        
        # Execute
        response = communication_client.get(
            f'/api/communication/tickets/{ticket_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == ticket_id
        assert data['title'] == 'Test Ticket'
        
        mock_communication_services['ticket'].get_ticket_by_id.assert_called_once_with(ticket_id)
    
    def test_update_ticket_success(self, communication_client, mock_communication_services):
        """Test successful ticket update."""
        # Setup
        ticket_id = '123e4567-e89b-12d3-a456-426614174000'
        update_data = {
            'status': 'in_progress',
            'priority': 'high',
            'assigned_to_id': '123e4567-e89b-12d3-a456-426614174001'
        }
        
        mock_ticket = Mock()
        mock_ticket.id = ticket_id
        mock_ticket.status = update_data['status']
        mock_ticket.priority = update_data['priority']
        mock_ticket.assigned_to_id = update_data['assigned_to_id']
        mock_ticket.updated_at = datetime.utcnow()
        
        mock_communication_services['ticket'].update_ticket.return_value = mock_ticket
        
        # Execute
        response = communication_client.put(
            f'/api/communication/tickets/{ticket_id}',
            json=update_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == update_data['status']
        assert data['priority'] == update_data['priority']
        
        mock_communication_services['ticket'].update_ticket.assert_called_once()
    
    def test_resolve_ticket_success(self, communication_client, mock_communication_services):
        """Test successful ticket resolution."""
        # Setup
        ticket_id = '123e4567-e89b-12d3-a456-426614174000'
        resolution_data = {
            'resolution': 'Issue has been resolved successfully'
        }
        
        mock_ticket = Mock()
        mock_ticket.id = ticket_id
        mock_ticket.status = 'resolved'
        mock_ticket.resolution = resolution_data['resolution']
        mock_ticket.resolved_at = datetime.utcnow()
        mock_ticket.updated_at = datetime.utcnow()
        
        mock_communication_services['ticket'].resolve_ticket.return_value = mock_ticket
        
        # Execute
        response = communication_client.post(
            f'/api/communication/tickets/{ticket_id}/resolve',
            json=resolution_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'resolved'
        assert data['resolution'] == resolution_data['resolution']
        
        mock_communication_services['ticket'].resolve_ticket.assert_called_once()


class TestMessagesAPI:
    """Test messages API endpoints."""
    
    def test_create_message_success(self, communication_client, mock_communication_services):
        """Test successful message creation."""
        # Setup
        message_data = {
            'ticket_id': '123e4567-e89b-12d3-a456-426614174000',
            'content': 'This is a test message',
            'message_type': 'text',
            'sender_id': '123e4567-e89b-12d3-a456-426614174001',
            'sender_type': 'user',
            'sender_name': 'Support Agent',
            'sender_email': 'support@example.com',
            'is_internal': False
        }
        
        mock_message = Mock()
        mock_message.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_message.ticket_id = message_data['ticket_id']
        mock_message.content = message_data['content']
        mock_message.message_type = message_data['message_type']
        mock_message.sender_name = message_data['sender_name']
        mock_message.status = 'sent'
        mock_message.created_at = datetime.utcnow()
        
        mock_communication_services['message'].create_message.return_value = mock_message
        
        # Execute
        response = communication_client.post(
            '/api/communication/messages',
            json=message_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['content'] == message_data['content']
        assert data['sender_name'] == message_data['sender_name']
        assert data['status'] == 'sent'
        
        mock_communication_services['message'].create_message.assert_called_once()
    
    def test_get_ticket_messages_success(self, communication_client, mock_communication_services):
        """Test successful ticket messages retrieval."""
        # Setup
        ticket_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_messages = [Mock(), Mock()]
        for i, message in enumerate(mock_messages):
            message.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            message.ticket_id = ticket_id
            message.content = f'Message {i}'
            message.sender_name = f'Sender {i}'
            message.status = 'sent'
            message.created_at = datetime.utcnow() - timedelta(hours=i)
        
        mock_communication_services['message'].get_ticket_messages.return_value = (mock_messages, 2)
        
        # Execute
        response = communication_client.get(
            f'/api/communication/tickets/{ticket_id}/messages',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['messages']) == 2
        assert data['pagination']['total'] == 2
        
        mock_communication_services['message'].get_ticket_messages.assert_called_once_with(ticket_id)
    
    def test_mark_message_as_read_success(self, communication_client, mock_communication_services):
        """Test successful message read status update."""
        # Setup
        message_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_message = Mock()
        mock_message.id = message_id
        mock_message.status = 'read'
        mock_message.read_at = datetime.utcnow()
        mock_message.updated_at = datetime.utcnow()
        
        mock_communication_services['message'].mark_as_read.return_value = mock_message
        
        # Execute
        response = communication_client.post(
            f'/api/communication/messages/{message_id}/read',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'read'
        assert data['read_at'] is not None
        
        mock_communication_services['message'].mark_as_read.assert_called_once_with(message_id)


class TestNotificationsAPI:
    """Test notifications API endpoints."""
    
    def test_create_notification_success(self, communication_client, mock_communication_services):
        """Test successful notification creation."""
        # Setup
        notification_data = {
            'recipient_id': '123e4567-e89b-12d3-a456-426614174000',
            'recipient_type': 'student',
            'recipient_email': 'student@example.com',
            'title': 'Test Notification',
            'content': 'This is a test notification',
            'notification_type': 'email',
            'channel': 'email'
        }
        
        mock_notification = Mock()
        mock_notification.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_notification.recipient_id = notification_data['recipient_id']
        mock_notification.title = notification_data['title']
        mock_notification.content = notification_data['content']
        mock_notification.notification_type = notification_data['notification_type']
        mock_notification.channel = notification_data['channel']
        mock_notification.status = 'pending'
        mock_notification.created_at = datetime.utcnow()
        
        mock_communication_services['notification'].create_notification.return_value = mock_notification
        
        # Execute
        response = communication_client.post(
            '/api/communication/notifications',
            json=notification_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['title'] == notification_data['title']
        assert data['status'] == 'pending'
        
        mock_communication_services['notification'].create_notification.assert_called_once()
    
    def test_get_notifications_success(self, communication_client, mock_communication_services):
        """Test successful notifications retrieval."""
        # Setup
        mock_notifications = [Mock(), Mock()]
        for i, notification in enumerate(mock_notifications):
            notification.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            notification.recipient_id = '123e4567-e89b-12d3-a456-426614174000'
            notification.title = f'Notification {i}'
            notification.content = f'Content {i}'
            notification.status = 'sent'
            notification.is_read = i == 0  # First one is read
            notification.created_at = datetime.utcnow() - timedelta(hours=i)
        
        mock_communication_services['notification'].search_notifications.return_value = (mock_notifications, 2)
        
        # Execute
        response = communication_client.get(
            '/api/communication/notifications',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['notifications']) == 2
        assert data['pagination']['total'] == 2
        
        mock_communication_services['notification'].search_notifications.assert_called_once()
    
    def test_send_notification_success(self, communication_client, mock_communication_services):
        """Test successful notification sending."""
        # Setup
        notification_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_notification = Mock()
        mock_notification.id = notification_id
        mock_notification.status = 'sent'
        mock_notification.sent_at = datetime.utcnow()
        mock_notification.updated_at = datetime.utcnow()
        
        mock_communication_services['notification'].send_notification.return_value = mock_notification
        
        # Execute
        response = communication_client.post(
            f'/api/communication/notifications/{notification_id}/send',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'sent'
        assert data['sent_at'] is not None
        
        mock_communication_services['notification'].send_notification.assert_called_once_with(notification_id)


class TestConversationsAPI:
    """Test conversations API endpoints."""
    
    def test_create_conversation_success(self, communication_client, mock_communication_services):
        """Test successful conversation creation."""
        # Setup
        conversation_data = {
            'title': 'Test Conversation',
            'is_group': False,
            'participants': ['123e4567-e89b-12d3-a456-426614174000', '123e4567-e89b-12d3-a456-426614174001']
        }
        
        mock_conversation = Mock()
        mock_conversation.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_conversation.title = conversation_data['title']
        mock_conversation.is_group = conversation_data['is_group']
        mock_conversation.participants = conversation_data['participants']
        mock_conversation.created_at = datetime.utcnow()
        
        mock_communication_services['conversation'].create_conversation.return_value = mock_conversation
        
        # Execute
        response = communication_client.post(
            '/api/communication/conversations',
            json=conversation_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['title'] == conversation_data['title']
        assert data['is_group'] == conversation_data['is_group']
        
        mock_communication_services['conversation'].create_conversation.assert_called_once()
    
    def test_get_conversations_success(self, communication_client, mock_communication_services):
        """Test successful conversations retrieval."""
        # Setup
        mock_conversations = [Mock(), Mock()]
        for i, conversation in enumerate(mock_conversations):
            conversation.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            conversation.title = f'Conversation {i}'
            conversation.is_group = False
            conversation.last_message_content = f'Last message {i}'
            conversation.last_message_at = datetime.utcnow() - timedelta(hours=i)
            conversation.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_communication_services['conversation'].search_conversations.return_value = (mock_conversations, 2)
        
        # Execute
        response = communication_client.get(
            '/api/communication/conversations',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['conversations']) == 2
        assert data['pagination']['total'] == 2
        
        mock_communication_services['conversation'].search_conversations.assert_called_once()
    
    def test_send_direct_message_success(self, communication_client, mock_communication_services):
        """Test successful direct message sending."""
        # Setup
        conversation_id = '123e4567-e89b-12d3-a456-426614174000'
        message_data = {
            'content': 'This is a direct message',
            'message_type': 'text',
            'sender_id': '123e4567-e89b-12d3-a456-426614174001',
            'sender_name': 'John Doe'
        }
        
        mock_message = Mock()
        mock_message.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_message.conversation_id = conversation_id
        mock_message.content = message_data['content']
        mock_message.sender_name = message_data['sender_name']
        mock_message.created_at = datetime.utcnow()
        
        mock_communication_services['conversation'].send_direct_message.return_value = mock_message
        
        # Execute
        response = communication_client.post(
            f'/api/communication/conversations/{conversation_id}/messages',
            json=message_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['content'] == message_data['content']
        assert data['sender_name'] == message_data['sender_name']
        
        mock_communication_services['conversation'].send_direct_message.assert_called_once()


class TestCommunicationAnalyticsAPI:
    """Test communication analytics API endpoints."""
    
    def test_get_ticket_stats_success(self, communication_client, mock_communication_services):
        """Test successful ticket statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_tickets = 500
        mock_stats.open_tickets = 50
        mock_stats.tickets_by_status = {'open': 50, 'in_progress': 100, 'resolved': 300, 'closed': 50}
        mock_stats.tickets_by_priority = {'low': 100, 'medium': 250, 'high': 120, 'urgent': 30}
        mock_stats.average_resolution_time = 24.5  # hours
        
        mock_communication_services['ticket'].get_ticket_stats.return_value = mock_stats
        
        # Execute
        response = communication_client.get(
            '/api/communication/tickets/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_tickets'] == 500
        assert data['open_tickets'] == 50
        
        mock_communication_services['ticket'].get_ticket_stats.assert_called_once()
    
    def test_get_notification_stats_success(self, communication_client, mock_communication_services):
        """Test successful notification statistics retrieval."""
        # Setup
        mock_stats = Mock()
        mock_stats.total_notifications = 1000
        mock_stats.sent_notifications = 950
        mock_stats.delivered_notifications = 900
        mock_stats.read_notifications = 700
        mock_stats.failed_notifications = 50
        mock_stats.delivery_rate = 0.9
        mock_stats.read_rate = 0.7
        
        mock_communication_services['notification'].get_notification_stats.return_value = mock_stats
        
        # Execute
        response = communication_client.get(
            '/api/communication/notifications/stats',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_notifications'] == 1000
        assert data['delivery_rate'] == 0.9
        
        mock_communication_services['notification'].get_notification_stats.assert_called_once()
    
    def test_get_dashboard_summary_success(self, communication_client, mock_communication_services):
        """Test successful dashboard summary retrieval."""
        # Setup
        mock_summary = {
            'tickets': {
                'total': 500,
                'open': 50,
                'resolved_this_month': 120
            },
            'messages': {
                'total': 2000,
                'sent_today': 45,
                'average_response_time': 2.5
            },
            'notifications': {
                'total': 1000,
                'sent_today': 150,
                'delivery_rate': 0.95
            }
        }
        
        mock_communication_services['combined'].get_dashboard_summary.return_value = mock_summary
        
        # Execute
        response = communication_client.get(
            '/api/communication/dashboard',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'tickets' in data
        assert 'messages' in data
        assert 'notifications' in data
        
        mock_communication_services['combined'].get_dashboard_summary.assert_called_once()


class TestCommunicationErrors:
    """Test communication API error handling."""
    
    def test_create_ticket_validation_error(self, communication_client, mock_communication_services):
        """Test ticket creation with validation error."""
        # Setup - invalid data
        ticket_data = {
            'title': '',  # Empty title should fail validation
            'description': '',  # Empty description should fail validation
            'category': 'invalid_category',  # Invalid category
            'priority': 'invalid_priority',  # Invalid priority
            'customer_email': 'invalid-email'  # Invalid email format
        }
        
        # Execute
        response = communication_client.post(
            '/api/communication/tickets',
            json=ticket_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_get_ticket_not_found(self, communication_client, mock_communication_services):
        """Test getting non-existent ticket."""
        # Setup
        ticket_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_communication_services['ticket'].get_ticket_by_id.return_value = None
        
        # Execute
        response = communication_client.get(
            f'/api/communication/tickets/{ticket_id}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert 'not found' in data['error'].lower()
    
    def test_unauthorized_access(self, communication_client):
        """Test unauthorized access to communication endpoints."""
        # Execute
        response = communication_client.get('/api/communication/tickets')
        
        # Assert
        assert response.status_code == 401
    
    def test_service_error_handling(self, communication_client, mock_communication_services):
        """Test handling of service layer errors."""
        # Setup
        mock_communication_services['ticket'].search_tickets.side_effect = Exception("Database error")
        
        # Execute
        response = communication_client.get(
            '/api/communication/tickets',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 500
        data = response.get_json()
        assert 'error' in data
    
    def test_invalid_ticket_status_update(self, communication_client, mock_communication_services):
        """Test ticket update with invalid status."""
        # Setup
        ticket_id = '123e4567-e89b-12d3-a456-426614174000'
        update_data = {
            'status': 'invalid_status'  # Invalid status
        }
        
        # Execute
        response = communication_client.put(
            f'/api/communication/tickets/{ticket_id}',
            json=update_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_message_to_closed_ticket(self, communication_client, mock_communication_services):
        """Test sending message to closed ticket."""
        # Setup
        message_data = {
            'ticket_id': '123e4567-e89b-12d3-a456-426614174000',
            'content': 'Test message',
            'sender_id': '123e4567-e89b-12d3-a456-426614174001',
            'sender_type': 'user',
            'sender_name': 'Test User',
            'sender_email': 'test@example.com'
        }
        
        # Mock service raising validation error for closed ticket
        from solmaior_backend.services.base import ValidationError
        mock_communication_services['message'].create_message.side_effect = ValidationError("Cannot send message to closed ticket")
        
        # Execute
        response = communication_client.post(
            '/api/communication/messages',
            json=message_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'closed ticket' in data['error'].lower()
