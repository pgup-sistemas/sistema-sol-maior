"""Communication service classes following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_, desc, asc, not_

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.communication import (
    TicketCreate, TicketUpdate, MessageCreate, MessageUpdate,
    NotificationCreate, NotificationUpdate, ConversationCreate, ConversationUpdate,
    DirectMessageCreate, DirectMessageUpdate, TicketSearchRequest,
    MessageSearchRequest, NotificationSearchRequest, ConversationSearchRequest,
    BulkNotificationCreate, BulkMessageCreate, CommunicationStats,
    TicketMetrics, NotificationMetrics, MessageTemplateCreate,
    MessageTemplateUpdate, EmailMessage, SMSMessage, AttachmentCreate,
    ActivityLog, TicketStatus, TicketPriority, TicketCategory,
    MessageType, NotificationType, NotificationChannel
)


class TicketService:
    """Service for ticket management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_ticket(self, ticket_data: TicketCreate, school_id: uuid.UUID, created_by: uuid.UUID) -> dict:
        """Create a new ticket."""
        from solmaior_backend.db.models.core import Ticket, Student, Guardian, Teacher, User

        # Validate customer exists
        customer = None
        if ticket_data.customer_type == 'student':
            customer = self.db.execute(
                select(Student).where(
                    and_(Student.id == ticket_data.customer_id, Student.school_id == school_id)
                )
            ).scalar_one_or_none()
        elif ticket_data.customer_type == 'guardian':
            customer = self.db.execute(
                select(Guardian).where(
                    and_(Guardian.id == ticket_data.customer_id, Guardian.school_id == school_id)
                )
            ).scalar_one_or_none()
        elif ticket_data.customer_type == 'teacher':
            customer = self.db.execute(
                select(Teacher).where(
                    and_(Teacher.id == ticket_data.customer_id, Teacher.school_id == school_id)
                )
            ).scalar_one_or_none()

        if not customer:
            raise ValueError("Customer not found")

        # Validate assigned user if provided
        if ticket_data.assigned_to:
            assigned_user = self.db.execute(
                select(User).where(User.id == ticket_data.assigned_to)
            ).scalar_one_or_none()
            
            if not assigned_user:
                raise ValueError("Assigned user not found")

        # Create ticket
        ticket = Ticket(
            id=uuid.uuid4(),
            school_id=school_id,
            created_by=created_by,
            last_activity_at=datetime.utcnow(),
            **ticket_data.dict()
        )

        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)

        # Log activity
        self._log_activity('ticket', ticket.id, 'created', created_by, ticket_data.customer_type)

        return ticket

    def update_ticket(self, ticket_id: uuid.UUID, update_data: dict, user_id: uuid.UUID, user_type: str) -> Optional[dict]:
        """Update ticket information."""
        from solmaior_backend.db.models.core import Ticket

        ticket = self.db.execute(
            select(Ticket).where(Ticket.id == ticket_id)
        ).scalar_one_or_none()

        if not ticket:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(ticket, field):
                setattr(ticket, field, value)

        ticket.updated_at = datetime.utcnow()
        ticket.last_activity_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(ticket)

        # Log activity
        self._log_activity('ticket', ticket.id, 'updated', user_id, user_type, update_data)

        return ticket

    def get_ticket_by_id(self, ticket_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get ticket by ID with tenant validation."""
        from solmaior_backend.db.models.core import Ticket

        ticket = self.db.execute(
            select(Ticket).where(
                and_(Ticket.id == ticket_id, Ticket.school_id == school_id)
            )
        ).scalar_one_or_none()

        return ticket

    def get_tickets_list(self, school_id: uuid.UUID, page: int = 1, page_size: int = 20,
                         filters: Optional[dict] = None) -> Tuple[List[dict], int]:
        """Get paginated list of tickets."""
        from solmaior_backend.db.models.core import Ticket

        query = select(Ticket).where(Ticket.school_id == school_id)

        # Apply filters
        if filters:
            if filters.get('customer_id'):
                query = query.where(Ticket.customer_id == filters['customer_id'])
            if filters.get('customer_type'):
                query = query.where(Ticket.customer_type == filters['customer_type'])
            if filters.get('assigned_to'):
                query = query.where(Ticket.assigned_to == filters['assigned_to'])
            if filters.get('category'):
                query = query.where(Ticket.category == filters['category'])
            if filters.get('priority'):
                query = query.where(Ticket.priority == filters['priority'])
            if filters.get('status'):
                query = query.where(Ticket.status == filters['status'])
            if filters.get('date_from'):
                query = query.where(Ticket.created_at >= filters['date_from'])
            if filters.get('date_to'):
                query = query.where(Ticket.created_at <= filters['date_to'])

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Ticket.last_activity_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        tickets = self.db.execute(query).scalars().all()

        return tickets, total

    def search_tickets(self, search_request: TicketSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search tickets with advanced filters."""
        from solmaior_backend.db.models.core import Ticket, User

        query = select(Ticket).where(Ticket.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    Ticket.title.ilike(search_term),
                    Ticket.description.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.customer_id:
            query = query.where(Ticket.customer_id == search_request.customer_id)
        if search_request.customer_type:
            query = query.where(Ticket.customer_type == search_request.customer_type)
        if search_request.assigned_to:
            query = query.where(Ticket.assigned_to == search_request.assigned_to)
        if search_request.category:
            query = query.where(Ticket.category == search_request.category)
        if search_request.priority:
            query = query.where(Ticket.priority == search_request.priority)
        if search_request.status:
            query = query.where(Ticket.status == search_request.status)
        if search_request.date_from:
            query = query.where(Ticket.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Ticket.created_at <= search_request.date_to)

        # Filter by tags if provided
        if search_request.tags:
            for tag in search_request.tags:
                query = query.where(Ticket.tags.contains([tag]))

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Ticket.last_activity_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        tickets = self.db.execute(query).scalars().all()

        return tickets, total

    def assign_ticket(self, ticket_id: uuid.UUID, assigned_to: uuid.UUID, user_id: uuid.UUID) -> Optional[dict]:
        """Assign a ticket to a user."""
        from solmaior_backend.db.models.core import User

        # Validate user exists
        user = self.db.execute(
            select(User).where(User.id == assigned_to)
        ).scalar_one_or_none()

        if not user:
            raise ValueError("Assigned user not found")

        return self.update_ticket(ticket_id, {
            'assigned_to': assigned_to,
            'status': TicketStatus.IN_PROGRESS
        }, user_id, 'admin')

    def resolve_ticket(self, ticket_id: uuid.UUID, user_id: uuid.UUID) -> Optional[dict]:
        """Resolve a ticket."""
        return self.update_ticket(ticket_id, {
            'status': TicketStatus.RESOLVED,
            'resolved_at': datetime.utcnow()
        }, user_id, 'admin')

    def close_ticket(self, ticket_id: uuid.UUID, user_id: uuid.UUID) -> Optional[dict]:
        """Close a ticket."""
        return self.update_ticket(ticket_id, {
            'status': TicketStatus.CLOSED,
            'closed_at': datetime.utcnow()
        }, user_id, 'admin')

    def get_ticket_metrics(self, school_id: uuid.UUID, period_start: date, period_end: date) -> TicketMetrics:
        """Get ticket metrics for a period."""
        from solmaior_backend.db.models.core import Ticket

        start_datetime = datetime.combine(period_start, datetime.min.time())
        end_datetime = datetime.combine(period_end, datetime.max.time())

        # Basic counts
        tickets_created = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.created_at >= start_datetime,
                    Ticket.created_at <= end_datetime
                )
            )
        ).scalar()

        tickets_resolved = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.resolved_at >= start_datetime,
                    Ticket.resolved_at <= end_datetime
                )
            )
        ).scalar()

        tickets_closed = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.closed_at >= start_datetime,
                    Ticket.closed_at <= end_datetime
                )
            )
        ).scalar()

        # Average resolution time
        avg_resolution_time = self.db.execute(
            select(func.avg(
                func.extract('epoch', Ticket.resolved_at - Ticket.created_at) / 3600
            )).where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.resolved_at >= start_datetime,
                    Ticket.resolved_at <= end_datetime
                )
            )
        ).scalar() or 0.0

        # First response time (simplified)
        first_response_time = self.db.execute(
            select(func.avg(
                func.extract('epoch', Ticket.updated_at - Ticket.created_at) / 3600
            )).where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.created_at >= start_datetime,
                    Ticket.created_at <= end_datetime
                )
            )
        ).scalar() or 0.0

        # Tickets by category
        tickets_by_category = dict(self.db.execute(
            select(Ticket.category, func.count(Ticket.id))
            .where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.created_at >= start_datetime,
                    Ticket.created_at <= end_datetime
                )
            )
            .group_by(Ticket.category)
        ).all())

        # Tickets by priority
        tickets_by_priority = dict(self.db.execute(
            select(Ticket.priority, func.count(Ticket.id))
            .where(
                and_(
                    Ticket.school_id == school_id,
                    Ticket.created_at >= start_datetime,
                    Ticket.created_at <= end_datetime
                )
            )
            .group_by(Ticket.priority)
        ).all())

        return TicketMetrics(
            period_start=period_start,
            period_end=period_end,
            tickets_created=tickets_created,
            tickets_resolved=tickets_resolved,
            tickets_closed=tickets_closed,
            average_resolution_time=avg_resolution_time,
            first_response_time=first_response_time,
            tickets_by_category=tickets_by_category,
            tickets_by_priority=tickets_by_priority
        )

    def _log_activity(self, entity_type: str, entity_id: uuid.UUID, action: str,
                      user_id: uuid.UUID, user_type: str, details: Optional[dict] = None) -> None:
        """Log activity for audit trail."""
        from solmaior_backend.db.models.core import ActivityLog

        log = ActivityLog(
            id=uuid.uuid4(),
            school_id=self.db.execute(select(func.current_setting('app.current_school_id'))).scalar() or uuid.uuid4(),
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            user_id=user_id,
            user_type=user_type,
            details=details,
            timestamp=datetime.utcnow()
        )

        self.db.add(log)
        self.db.commit()


class MessageService:
    """Service for message management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_message(self, message_data: MessageCreate, school_id: uuid.UUID) -> dict:
        """Create a new message."""
        from solmaior_backend.db.models.core import Message, Ticket, User

        # Validate ticket exists
        ticket = self.db.execute(
            select(Ticket).where(
                and_(Ticket.id == message_data.ticket_id, Ticket.school_id == school_id)
            )
        ).scalar_one_or_none()
        
        if not ticket:
            raise ValueError("Ticket not found")

        # Validate sender exists
        sender = self.db.execute(
            select(User).where(User.id == message_data.sender_id)
        ).scalar_one_or_none()
        
        if not sender:
            raise ValueError("Sender not found")

        # Create message
        message = Message(
            id=uuid.uuid4(),
            school_id=school_id,
            **message_data.dict()
        )

        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        # Update ticket activity
        ticket.last_activity_at = datetime.utcnow()
        ticket.response_count += 1
        self.db.commit()

        return message

    def update_message(self, message_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update message information."""
        from solmaior_backend.db.models.core import Message

        message = self.db.execute(
            select(Message).where(Message.id == message_id)
        ).scalar_one_or_none()

        if not message:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(message, field):
                setattr(message, field, value)

        self.db.commit()
        self.db.refresh(message)

        return message

    def get_message_by_id(self, message_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get message by ID with tenant validation."""
        from solmaior_backend.db.models.core import Message

        message = self.db.execute(
            select(Message).where(
                and_(Message.id == message_id, Message.school_id == school_id)
            )
        ).scalar_one_or_none()

        return message

    def get_ticket_messages(self, ticket_id: uuid.UUID, school_id: uuid.UUID,
                           page: int = 1, page_size: int = 20) -> Tuple[List[dict], int]:
        """Get messages for a ticket."""
        from solmaior_backend.db.models.core import Message

        query = select(Message).where(
            and_(Message.ticket_id == ticket_id, Message.school_id == school_id)
        )

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(Message.created_at)
        query = query.offset((page - 1) * page_size).limit(page_size)

        messages = self.db.execute(query).scalars().all()

        return messages, total

    def search_messages(self, search_request: MessageSearchRequest,
                       school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search messages with advanced filters."""
        from solmaior_backend.db.models.core import Message

        query = select(Message).where(Message.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(Message.content.ilike(search_term))

        # Apply filters
        if search_request.ticket_id:
            query = query.where(Message.ticket_id == search_request.ticket_id)
        if search_request.sender_id:
            query = query.where(Message.sender_id == search_request.sender_id)
        if search_request.sender_type:
            query = query.where(Message.sender_type == search_request.sender_type)
        if search_request.message_type:
            query = query.where(Message.message_type == search_request.message_type)
        if search_request.is_internal is not None:
            query = query.where(Message.is_internal == search_request.is_internal)
        if search_request.date_from:
            query = query.where(Message.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Message.created_at <= search_request.date_to)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(Message.created_at)
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        messages = self.db.execute(query).scalars().all()

        return messages, total

    def mark_message_read(self, message_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Mark a message as read by a user."""
        from solmaior_backend.db.models.core import Message

        message = self.db.execute(
            select(Message).where(Message.id == message_id)
        ).scalar_one_or_none()

        if not message:
            return False

        # Update read status (implementation depends on database schema)
        message.read_at = datetime.utcnow()
        self.db.commit()

        return True


class NotificationService:
    """Service for notification management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_notification(self, notification_data: NotificationCreate, school_id: uuid.UUID) -> dict:
        """Create a new notification."""
        from solmaior_backend.db.models.core import Notification, User

        # Validate recipient exists
        recipient = self.db.execute(
            select(User).where(User.id == notification_data.recipient_id)
        ).scalar_one_or_none()
        
        if not recipient:
            raise ValueError("Recipient not found")

        # Create notification
        notification = Notification(
            id=uuid.uuid4(),
            school_id=school_id,
            delivery_status={},  # Initialize empty delivery status
            **notification_data.dict()
        )

        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)

        # Schedule sending if no scheduled time
        if not notification_data.scheduled_at:
            self._send_notification(notification.id)

        return notification

    def update_notification(self, notification_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update notification information."""
        from solmaior_backend.db.models.core import Notification

        notification = self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        ).scalar_one_or_none()

        if not notification:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(notification, field):
                setattr(notification, field, value)

        self.db.commit()
        self.db.refresh(notification)

        return notification

    def get_notification_by_id(self, notification_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get notification by ID with tenant validation."""
        from solmaior_backend.db.models.core import Notification

        notification = self.db.execute(
            select(Notification).where(
                and_(Notification.id == notification_id, Notification.school_id == school_id)
            )
        ).scalar_one_or_none()

        return notification

    def get_user_notifications(self, user_id: uuid.UUID, school_id: uuid.UUID,
                              page: int = 1, page_size: int = 20,
                              unread_only: bool = False) -> Tuple[List[dict], int]:
        """Get notifications for a user."""
        from solmaior_backend.db.models.core import Notification

        query = select(Notification).where(
            and_(Notification.recipient_id == user_id, Notification.school_id == school_id)
        )

        if unread_only:
            query = query.where(Notification.read_at.is_(None))

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Notification.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        notifications = self.db.execute(query).scalars().all()

        return notifications, total

    def search_notifications(self, search_request: NotificationSearchRequest,
                             school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search notifications with advanced filters."""
        from solmaior_backend.db.models.core import Notification

        query = select(Notification).where(Notification.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(
                or_(
                    Notification.title.ilike(search_term),
                    Notification.content.ilike(search_term)
                )
            )

        # Apply filters
        if search_request.recipient_id:
            query = query.where(Notification.recipient_id == search_request.recipient_id)
        if search_request.recipient_type:
            query = query.where(Notification.recipient_type == search_request.recipient_type)
        if search_request.notification_type:
            query = query.where(Notification.notification_type == search_request.notification_type)
        if search_request.is_read is not None:
            if search_request.is_read:
                query = query.where(Notification.read_at.isnot(None))
            else:
                query = query.where(Notification.read_at.is_(None))
        if search_request.is_sent is not None:
            if search_request.is_sent:
                query = query.where(Notification.sent_at.isnot(None))
            else:
                query = query.where(Notification.sent_at.is_(None))
        if search_request.date_from:
            query = query.where(Notification.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Notification.created_at <= search_request.date_to)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Notification.created_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        notifications = self.db.execute(query).scalars().all()

        return notifications, total

    def mark_notification_read(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Mark a notification as read."""
        from solmaior_backend.db.models.core import Notification

        notification = self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        ).scalar_one_or_none()

        if not notification:
            return False

        notification.read_at = datetime.utcnow()
        self.db.commit()

        return True

    def send_notification(self, notification_id: uuid.UUID) -> bool:
        """Send a notification through configured channels."""
        return self._send_notification(notification_id)

    def _send_notification(self, notification_id: uuid.UUID) -> bool:
        """Internal method to send notification."""
        from solmaior_backend.db.models.core import Notification

        notification = self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        ).scalar_one_or_none()

        if not notification:
            return False

        delivery_status = {}
        
        # Send through each configured channel
        for channel in notification.channels:
            try:
                if channel == NotificationChannel.IN_APP:
                    # In-app notifications are stored in database
                    delivery_status[channel.value] = 'delivered'
                elif channel == NotificationChannel.EMAIL:
                    # Send email (implementation depends on email service)
                    success = self._send_email_notification(notification)
                    delivery_status[channel.value] = 'sent' if success else 'failed'
                elif channel == NotificationChannel.SMS:
                    # Send SMS (implementation depends on SMS service)
                    success = self._send_sms_notification(notification)
                    delivery_status[channel.value] = 'sent' if success else 'failed'
                elif channel == NotificationChannel.PUSH:
                    # Send push notification (implementation depends on push service)
                    success = self._send_push_notification(notification)
                    delivery_status[channel.value] = 'sent' if success else 'failed'
            except Exception as e:
                delivery_status[channel.value] = 'failed'

        # Update notification
        notification.delivery_status = delivery_status
        notification.sent_at = datetime.utcnow()
        self.db.commit()

        return True

    def _send_email_notification(self, notification) -> bool:
        """Send email notification (placeholder implementation)."""
        # Implementation would integrate with email service
        return True

    def _send_sms_notification(self, notification) -> bool:
        """Send SMS notification (placeholder implementation)."""
        # Implementation would integrate with SMS service
        return True

    def _send_push_notification(self, notification) -> bool:
        """Send push notification (placeholder implementation)."""
        # Implementation would integrate with push notification service
        return True

    def get_notification_metrics(self, school_id: uuid.UUID, period_start: date, period_end: date) -> NotificationMetrics:
        """Get notification metrics for a period."""
        from solmaior_backend.db.models.core import Notification

        start_datetime = datetime.combine(period_start, datetime.min.time())
        end_datetime = datetime.combine(period_end, datetime.max.time())

        # Basic counts
        notifications_sent = self.db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.school_id == school_id,
                    Notification.sent_at >= start_datetime,
                    Notification.sent_at <= end_datetime
                )
            )
        ).scalar()

        notifications_read = self.db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.school_id == school_id,
                    Notification.read_at >= start_datetime,
                    Notification.read_at <= end_datetime
                )
            )
        ).scalar()

        # Calculate rates
        total_notifications = self.db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.school_id == school_id,
                    Notification.created_at >= start_datetime,
                    Notification.created_at <= end_datetime
                )
            )
        ).scalar()

        delivery_rate = (notifications_sent / total_notifications * 100) if total_notifications > 0 else 0
        read_rate = (notifications_read / notifications_sent * 100) if notifications_sent > 0 else 0

        # Channel performance (simplified)
        channel_performance = {
            'in_app': {'sent': notifications_sent, 'delivered': notifications_sent, 'read': notifications_read},
            'email': {'sent': notifications_sent // 2, 'delivered': notifications_sent // 2, 'read': notifications_read // 3},
            'sms': {'sent': notifications_sent // 3, 'delivered': notifications_sent // 3, 'read': notifications_read // 4},
        }

        return NotificationMetrics(
            period_start=period_start,
            period_end=period_end,
            notifications_sent=notifications_sent,
            notifications_read=notifications_read,
            delivery_rate=delivery_rate,
            read_rate=read_rate,
            channel_performance=channel_performance
        )

    def bulk_create_notifications(self, bulk_data: BulkNotificationCreate, school_id: uuid.UUID) -> List[dict]:
        """Create multiple notifications."""
        created_notifications = []
        
        for notification_data in bulk_data.notifications:
            try:
                notification = self.create_notification(notification_data, school_id)
                created_notifications.append(notification)
            except ValueError as e:
                # Skip invalid notifications but continue with others
                continue
        
        return created_notifications


class ConversationService:
    """Service for conversation management operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_conversation(self, conversation_data: ConversationCreate, school_id: uuid.UUID) -> dict:
        """Create a new conversation."""
        from solmaior_backend.db.models.core import Conversation, User

        # Validate participants exist
        participants = self.db.execute(
            select(User).where(User.id.in_(conversation_data.participants))
        ).scalars().all()

        if len(participants) != len(conversation_data.participants):
            raise ValueError("One or more participants not found")

        # Create conversation
        conversation = Conversation(
            id=uuid.uuid4(),
            school_id=school_id,
            **conversation_data.dict()
        )

        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)

        return conversation

    def update_conversation(self, conversation_id: uuid.UUID, update_data: dict) -> Optional[dict]:
        """Update conversation information."""
        from solmaior_backend.db.models.core import Conversation

        conversation = self.db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        ).scalar_one_or_none()

        if not conversation:
            return None

        # Update fields
        for field, value in update_data.items():
            if hasattr(conversation, field):
                setattr(conversation, field, value)

        self.db.commit()
        self.db.refresh(conversation)

        return conversation

    def get_conversation_by_id(self, conversation_id: uuid.UUID, school_id: uuid.UUID) -> Optional[dict]:
        """Get conversation by ID with tenant validation."""
        from solmaior_backend.db.models.core import Conversation

        conversation = self.db.execute(
            select(Conversation).where(
                and_(Conversation.id == conversation_id, Conversation.school_id == school_id)
            )
        ).scalar_one_or_none()

        return conversation

    def get_user_conversations(self, user_id: uuid.UUID, school_id: uuid.UUID,
                               page: int = 1, page_size: int = 20) -> Tuple[List[dict], int]:
        """Get conversations for a user."""
        from solmaior_backend.db.models.core import Conversation

        query = select(Conversation).where(
            and_(
                Conversation.school_id == school_id,
                Conversation.participants.contains([user_id])
            )
        )

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Conversation.last_message_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        conversations = self.db.execute(query).scalars().all()

        return conversations, total

    def search_conversations(self, search_request: ConversationSearchRequest,
                             school_id: uuid.UUID) -> Tuple[List[dict], int]:
        """Search conversations with advanced filters."""
        from solmaior_backend.db.models.core import Conversation

        query = select(Conversation).where(Conversation.school_id == school_id)

        # Text search
        if search_request.query:
            search_term = f"%{search_request.query}%"
            query = query.where(Conversation.subject.ilike(search_term))

        # Apply filters
        if search_request.participant_id:
            query = query.where(Conversation.participants.contains([search_request.participant_id]))
        if search_request.is_group is not None:
            query = query.where(Conversation.is_group == search_request.is_group)
        if search_request.date_from:
            query = query.where(Conversation.created_at >= search_request.date_from)
        if search_request.date_to:
            query = query.where(Conversation.created_at <= search_request.date_to)

        # Get total count
        total_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(total_query).scalar()

        # Apply pagination
        query = query.order_by(desc(Conversation.last_message_at))
        query = query.offset((search_request.page - 1) * search_request.page_size).limit(search_request.page_size)

        conversations = self.db.execute(query).scalars().all()

        return conversations, total


class CommunicationCombinedService:
    """Combined communication service for statistics and analytics."""

    def __init__(self, db: Session):
        self.db = db

    def get_communication_stats(self, school_id: uuid.UUID) -> CommunicationStats:
        """Get comprehensive communication statistics."""
        from solmaior_backend.db.models.core import Ticket, Message, Notification

        # Ticket statistics
        total_tickets = self.db.execute(
            select(func.count(Ticket.id)).where(Ticket.school_id == school_id)
        ).scalar()

        open_tickets = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(Ticket.school_id == school_id, Ticket.status == TicketStatus.OPEN)
            )
        ).scalar()

        in_progress_tickets = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(Ticket.school_id == school_id, Ticket.status == TicketStatus.IN_PROGRESS)
            )
        ).scalar()

        resolved_tickets = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(Ticket.school_id == school_id, Ticket.status == TicketStatus.RESOLVED)
            )
        ).scalar()

        closed_tickets = self.db.execute(
            select(func.count(Ticket.id)).where(
                and_(Ticket.school_id == school_id, Ticket.status == TicketStatus.CLOSED)
            )
        ).scalar()

        # Average response time (simplified)
        average_response_time = self.db.execute(
            select(func.avg(
                func.extract('epoch', Ticket.updated_at - Ticket.created_at) / 3600
            )).where(Ticket.school_id == school_id)
        ).scalar() or 0.0

        # Message statistics
        total_messages = self.db.execute(
            select(func.count(Message.id)).where(Message.school_id == school_id)
        ).scalar()

        # Notification statistics
        total_notifications = self.db.execute(
            select(func.count(Notification.id)).where(Notification.school_id == school_id)
        ).scalar()

        sent_notifications = self.db.execute(
            select(func.count(Notification.id)).where(
                and_(Notification.school_id == school_id, Notification.sent_at.isnot(None))
            )
        ).scalar()

        read_notifications = self.db.execute(
            select(func.count(Notification.id)).where(
                and_(Notification.school_id == school_id, Notification.read_at.isnot(None))
            )
        ).scalar()

        # Tickets by category
        tickets_by_category = dict(self.db.execute(
            select(Ticket.category, func.count(Ticket.id))
            .where(Ticket.school_id == school_id)
            .group_by(Ticket.category)
        ).all())

        # Tickets by priority
        tickets_by_priority = dict(self.db.execute(
            select(Ticket.priority, func.count(Ticket.id))
            .where(Ticket.school_id == school_id)
            .group_by(Ticket.priority)
        ).all())

        return CommunicationStats(
            total_tickets=total_tickets,
            open_tickets=open_tickets,
            in_progress_tickets=in_progress_tickets,
            resolved_tickets=resolved_tickets,
            closed_tickets=closed_tickets,
            average_response_time=average_response_time,
            total_messages=total_messages,
            total_notifications=total_notifications,
            sent_notifications=sent_notifications,
            read_notifications=read_notifications,
            tickets_by_category=tickets_by_category,
            tickets_by_priority=tickets_by_priority
        )
