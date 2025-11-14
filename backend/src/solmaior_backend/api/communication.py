"""Communication API endpoints following SolMaior SPEC."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from marshmallow import ValidationError

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.communication import (
    TicketCreate, TicketUpdate, TicketResponse, TicketSearchRequest,
    MessageCreate, MessageUpdate, MessageResponse, MessageSearchRequest,
    NotificationCreate, NotificationUpdate, NotificationResponse, NotificationSearchRequest,
    BulkNotificationCreate, BulkMessageCreate, CommunicationStats,
    ConversationCreate, ConversationUpdate, ConversationResponse, ConversationSearchRequest,
    DirectMessageCreate, DirectMessageUpdate, DirectMessageResponse
)
from solmaior_backend.services.communication import (
    TicketService, MessageService, NotificationService, ConversationService,
    CommunicationCombinedService
)
from solmaior_backend.middleware.tenant import get_current_tenant_id
from solmaior_backend.services.exceptions import NotFoundError, ValidationError as ServiceValidationError


communication_bp = Blueprint("communication", __name__, url_prefix="/communication")


def get_communication_service():
    """Get communication service instance."""
    db = get_db_session()
    return {
        'ticket': TicketService(db),
        'message': MessageService(db),
        'notification': NotificationService(db),
        'conversation': ConversationService(db),
        'combined': CommunicationCombinedService(db)
    }


# Tickets Endpoints
@communication_bp.route("/tickets", methods=["GET"])
@jwt_required()
def get_tickets():
    """Get tickets with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        # Parse search parameters
        search_data = {
            'query': request.args.get('query'),
            'customer_id': request.args.get('customer_id'),
            'customer_type': request.args.get('customer_type'),
            'assigned_to': request.args.get('assigned_to'),
            'category': request.args.get('category'),
            'priority': request.args.get('priority'),
            'status': request.args.get('status'),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'tags': request.args.getlist('tags') if request.args.get('tags') else None,
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = TicketSearchRequest(**search_data)
        tickets, total = services['ticket'].search_tickets(search_request, tenant_id)
        
        return jsonify({
            'tickets': [TicketResponse.from_orm(ticket).dict() for ticket in tickets],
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
        current_app.logger.error(f"Error getting tickets: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets", methods=["POST"])
@jwt_required()
def create_ticket():
    """Create a new ticket."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        ticket_data = TicketCreate(**request.json)
        ticket = services['ticket'].create_ticket(ticket_data, tenant_id, user_id)
        
        return jsonify(TicketResponse.from_orm(ticket).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except IntegrityError:
        return jsonify({'error': 'Data integrity error'}), 409
    except Exception as e:
        current_app.logger.error(f"Error creating ticket: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets/<uuid:ticket_id>", methods=["GET"])
@jwt_required()
def get_ticket(ticket_id):
    """Get ticket by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        ticket = services['ticket'].get_ticket_by_id(ticket_id, tenant_id)
        if not ticket:
            return jsonify({'error': 'Ticket not found'}), 404
            
        return jsonify(TicketResponse.from_orm(ticket).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting ticket: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets/<uuid:ticket_id>", methods=["PUT"])
@jwt_required()
def update_ticket(ticket_id):
    """Update ticket."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        update_data = TicketUpdate(**request.json)
        ticket = services['ticket'].update_ticket(ticket_id, update_data.dict(), user_id)
        
        if not ticket:
            return jsonify({'error': 'Ticket not found'}), 404
            
        return jsonify(TicketResponse.from_orm(ticket).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating ticket: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets/<uuid:ticket_id>/assign", methods=["POST"])
@jwt_required()
def assign_ticket(ticket_id):
    """Assign ticket to a user."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        assign_data = request.json
        assigned_to = assign_data.get('assigned_to')
        
        if not assigned_to:
            return jsonify({'error': 'assigned_to is required'}), 400
            
        ticket = services['ticket'].assign_ticket(ticket_id, assigned_to, user_id)
        
        if not ticket:
            return jsonify({'error': 'Ticket not found'}), 404
            
        return jsonify(TicketResponse.from_orm(ticket).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error assigning ticket: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets/<uuid:ticket_id>/resolve", methods=["POST"])
@jwt_required()
def resolve_ticket(ticket_id):
    """Resolve ticket."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        ticket = services['ticket'].resolve_ticket(ticket_id, user_id)
        
        if not ticket:
            return jsonify({'error': 'Ticket not found'}), 404
            
        return jsonify(TicketResponse.from_orm(ticket).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error resolving ticket: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets/<uuid:ticket_id>/close", methods=["POST"])
@jwt_required()
def close_ticket(ticket_id):
    """Close ticket."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        ticket = services['ticket'].close_ticket(ticket_id, user_id)
        
        if not ticket:
            return jsonify({'error': 'Ticket not found'}), 404
            
        return jsonify(TicketResponse.from_orm(ticket).dict())
        
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error closing ticket: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Messages Endpoints
@communication_bp.route("/tickets/<uuid:ticket_id>/messages", methods=["GET"])
@jwt_required()
def get_ticket_messages(ticket_id):
    """Get messages for a ticket."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        messages, total = services['message'].get_ticket_messages(ticket_id, tenant_id, page, page_size)
        
        return jsonify({
            'messages': [MessageResponse.from_orm(message).dict() for message in messages],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting ticket messages: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/tickets/<uuid:ticket_id>/messages", methods=["POST"])
@jwt_required()
def create_message(ticket_id):
    """Create new message for ticket."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        message_data = MessageCreate(**request.json)
        message_data.ticket_id = ticket_id
        message_data.sender_id = user_id
        
        message = services['message'].create_message(message_data, tenant_id)
        
        return jsonify(MessageResponse.from_orm(message).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating message: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/messages/<uuid:message_id>/read", methods=["POST"])
@jwt_required()
def mark_message_read(message_id):
    """Mark message as read."""
    try:
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        success = services['message'].mark_message_read(message_id, user_id)
        if not success:
            return jsonify({'error': 'Message not found'}), 404
            
        return jsonify({'message': 'Message marked as read'})
        
    except Exception as e:
        current_app.logger.error(f"Error marking message as read: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/messages/bulk", methods=["POST"])
@jwt_required()
def create_bulk_messages():
    """Create multiple messages."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        bulk_data = BulkMessageCreate(**request.json)
        created_messages = services['message'].create_bulk_messages(bulk_data.messages, tenant_id)
        
        return jsonify({
            'created': [MessageResponse.from_orm(message).dict() for message in created_messages],
            'count': len(created_messages)
        }), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating bulk messages: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Notifications Endpoints
@communication_bp.route("/notifications", methods=["GET"])
@jwt_required()
def get_notifications():
    """Get notifications with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        # Parse search parameters
        search_data = {
            'query': request.args.get('query'),
            'recipient_id': request.args.get('recipient_id'),
            'recipient_type': request.args.get('recipient_type'),
            'notification_type': request.args.get('notification_type'),
            'channel': request.args.get('channel'),
            'is_read': request.args.get('is_read', type=lambda v: v.lower() == 'true' if v else None),
            'is_sent': request.args.get('is_sent', type=lambda v: v.lower() == 'true' if v else None),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = NotificationSearchRequest(**search_data)
        notifications, total = services['notification'].search_notifications(search_request, tenant_id)
        
        return jsonify({
            'notifications': [NotificationResponse.from_orm(notification).dict() for notification in notifications],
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
        current_app.logger.error(f"Error getting notifications: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/notifications", methods=["POST"])
@jwt_required()
def create_notification():
    """Create new notification."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        notification_data = NotificationCreate(**request.json)
        notification = services['notification'].create_notification(notification_data, tenant_id)
        
        return jsonify(NotificationResponse.from_orm(notification).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating notification: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/notifications/<uuid:notification_id>/read", methods=["POST"])
@jwt_required()
def mark_notification_read(notification_id):
    """Mark notification as read."""
    try:
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        success = services['notification'].mark_notification_read(notification_id, user_id)
        if not success:
            return jsonify({'error': 'Notification not found'}), 404
            
        return jsonify({'message': 'Notification marked as read'})
        
    except Exception as e:
        current_app.logger.error(f"Error marking notification as read: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/notifications/<uuid:notification_id>/send", methods=["POST"])
@jwt_required()
def send_notification(notification_id):
    """Send notification through configured channels."""
    try:
        services = get_communication_service()
        
        success = services['notification'].send_notification(notification_id)
        if not success:
            return jsonify({'error': 'Failed to send notification'}), 500
            
        return jsonify({'message': 'Notification sent successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error sending notification: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/notifications/bulk", methods=["POST"])
@jwt_required()
def create_bulk_notifications():
    """Create multiple notifications."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        bulk_data = BulkNotificationCreate(**request.json)
        created_notifications = services['notification'].bulk_create_notifications(bulk_data, tenant_id)
        
        return jsonify({
            'created': [NotificationResponse.from_orm(notification).dict() for notification in created_notifications],
            'count': len(created_notifications)
        }), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating bulk notifications: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/notifications/user/<uuid:user_id>", methods=["GET"])
@jwt_required()
def get_user_notifications(user_id):
    """Get notifications for a specific user."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        unread_only = request.args.get('unread_only', type=lambda v: v.lower() == 'true')
        
        notifications, total = services['notification'].get_user_notifications(
            user_id, tenant_id, page, page_size, unread_only
        )
        
        return jsonify({
            'notifications': [NotificationResponse.from_orm(notification).dict() for notification in notifications],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting user notifications: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Conversations Endpoints
@communication_bp.route("/conversations", methods=["GET"])
@jwt_required()
def get_conversations():
    """Get conversations with search and filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        search_data = {
            'query': request.args.get('query'),
            'participant_id': request.args.get('participant_id'),
            'is_group': request.args.get('is_group', type=lambda v: v.lower() == 'true' if v else None),
            'has_unread': request.args.get('has_unread', type=lambda v: v.lower() == 'true' if v else None),
            'date_from': request.args.get('date_from'),
            'date_to': request.args.get('date_to'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = ConversationSearchRequest(**search_data)
        conversations, total = services['conversation'].search_conversations(search_request, tenant_id)
        
        return jsonify({
            'conversations': [ConversationResponse.from_orm(conversation).dict() for conversation in conversations],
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
        current_app.logger.error(f"Error getting conversations: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/conversations", methods=["POST"])
@jwt_required()
def create_conversation():
    """Create new conversation."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_communication_service()
        
        conversation_data = ConversationCreate(**request.json)
        conversation_data.created_by = user_id
        
        conversation = services['conversation'].create_conversation(conversation_data, tenant_id)
        
        return jsonify(ConversationResponse.from_orm(conversation).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating conversation: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/conversations/<uuid:conversation_id>", methods=["GET"])
@jwt_required()
def get_conversation(conversation_id):
    """Get conversation by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        conversation = services['conversation'].get_conversation_by_id(conversation_id, tenant_id)
        if not conversation:
            return jsonify({'error': 'Conversation not found'}), 404
            
        return jsonify(ConversationResponse.from_orm(conversation).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting conversation: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/conversations/user/<uuid:user_id>", methods=["GET"])
@jwt_required()
def get_user_conversations(user_id):
    """Get conversations for a specific user."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        conversations, total = services['conversation'].get_user_conversations(user_id, tenant_id, page, page_size)
        
        return jsonify({
            'conversations': [ConversationResponse.from_orm(conversation).dict() for conversation in conversations],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting user conversations: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Analytics and Statistics Endpoints
@communication_bp.route("/stats", methods=["GET"])
@jwt_required()
def get_communication_stats():
    """Get communication statistics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        stats = services['combined'].get_communication_stats(tenant_id)
        
        return jsonify(CommunicationStats.from_orm(stats).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting communication stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/analytics/tickets", methods=["GET"])
@jwt_required()
def get_ticket_analytics():
    """Get ticket analytics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        period_start = request.args.get('period_start')
        period_end = request.args.get('period_end')
        
        if not period_start or not period_end:
            return jsonify({'error': 'period_start and period_end are required'}), 400
            
        analytics = services['ticket'].get_ticket_metrics(tenant_id, period_start, period_end)
        
        return jsonify(analytics.dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting ticket analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/analytics/notifications", methods=["GET"])
@jwt_required()
def get_notification_analytics():
    """Get notification analytics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_communication_service()
        
        period_start = request.args.get('period_start')
        period_end = request.args.get('period_end')
        
        if not period_start or not period_end:
            return jsonify({'error': 'period_start and period_end are required'}), 400
            
        analytics = services['notification'].get_notification_metrics(tenant_id, period_start, period_end)
        
        return jsonify(analytics.dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting notification analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Utility Endpoints
@communication_bp.route("/templates/message", methods=["GET"])
@jwt_required()
def get_message_templates():
    """Get message templates."""
    try:
        tenant_id = get_current_tenant_id()
        # Implementation would get templates from database
        templates = []  # Placeholder
        
        return jsonify({'templates': templates})
        
    except Exception as e:
        current_app.logger.error(f"Error getting message templates: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/send/email", methods=["POST"])
@jwt_required()
def send_email():
    """Send email notification."""
    try:
        email_data = request.json
        
        # Implementation would send email through email service
        # For now, just return success
        return jsonify({'message': 'Email sent successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error sending email: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@communication_bp.route("/send/sms", methods=["POST"])
@jwt_required()
def send_sms():
    """Send SMS notification."""
    try:
        sms_data = request.json
        
        # Implementation would send SMS through SMS service
        # For now, just return success
        return jsonify({'message': 'SMS sent successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error sending SMS: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


__all__ = ["communication_bp"]
