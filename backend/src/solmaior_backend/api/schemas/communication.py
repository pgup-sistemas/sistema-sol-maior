"""Communication module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


class TicketStatus(str, Enum):
    """Ticket status values."""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING_CUSTOMER = "pending_customer"
    PENDING_INTERNAL = "pending_internal"
    RESOLVED = "resolved"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class TicketPriority(str, Enum):
    """Ticket priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class TicketCategory(str, Enum):
    """Ticket categories."""
    TECHNICAL = "technical"
    BILLING = "billing"
    ACADEMIC = "academic"
    ADMINISTRATIVE = "administrative"
    GENERAL = "general"


class MessageType(str, Enum):
    """Message types."""
    TEXT = "text"
    ATTACHMENT = "attachment"
    IMAGE = "image"
    SYSTEM = "system"
    EMAIL = "email"
    SMS = "sms"


class NotificationType(str, Enum):
    """Notification types."""
    LESSON_REMINDER = "lesson_reminder"
    PAYMENT_DUE = "payment_due"
    TICKET_UPDATE = "ticket_update"
    SYSTEM_ANNOUNCEMENT = "system_announcement"
    LESSON_CANCELLED = "lesson_cancelled"
    NEW_MESSAGE = "new_message"
    HOMEWORK_ASSIGNED = "homework_assigned"
    EXAM_SCHEDULED = "exam_scheduled"


class NotificationChannel(str, Enum):
    """Notification channels."""
    IN_APP = "in_app"
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WHATSAPP = "whatsapp"


# Ticket Schemas
class TicketBase(BaseModel):
    """Base ticket schema."""
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)
    category: TicketCategory
    priority: TicketPriority = TicketPriority.NORMAL
    status: TicketStatus = TicketStatus.OPEN
    assigned_to: Optional[uuid.UUID] = None
    tags: Optional[List[str]] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None


class TicketCreate(TicketBase):
    """Schema for creating tickets."""
    customer_id: uuid.UUID
    customer_type: str  # 'student', 'guardian', 'teacher'


class TicketUpdate(BaseModel):
    """Schema for updating tickets."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1, max_length=2000)
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    assigned_to: Optional[uuid.UUID] = None
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class TicketResponse(TicketBase):
    """Schema for ticket response."""
    id: uuid.UUID
    school_id: uuid.UUID
    customer_id: uuid.UUID
    customer_type: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    last_activity_at: datetime
    response_count: int = 0

    class Config:
        from_attributes = True


# Message Schemas
class MessageBase(BaseModel):
    """Base message schema."""
    content: str = Field(..., min_length=1, max_length=2000)
    message_type: MessageType = MessageType.TEXT
    metadata: Optional[Dict[str, Any]] = None


class MessageCreate(MessageBase):
    """Schema for creating messages."""
    ticket_id: uuid.UUID
    sender_id: uuid.UUID
    sender_type: str  # 'student', 'guardian', 'teacher', 'admin'
    is_internal: bool = False
    attachments: Optional[List[uuid.UUID]] = None


class MessageUpdate(BaseModel):
    """Schema for updating messages."""
    content: Optional[str] = Field(None, min_length=1, max_length=2000)
    metadata: Optional[Dict[str, Any]] = None


class MessageResponse(MessageBase):
    """Schema for message response."""
    id: uuid.UUID
    ticket_id: uuid.UUID
    sender_id: uuid.UUID
    sender_type: str
    is_internal: bool
    created_at: datetime
    updated_at: datetime
    read_at: Optional[datetime] = None
    attachments: List[uuid.UUID]

    class Config:
        from_attributes = True


# Notification Schemas
class NotificationBase(BaseModel):
    """Base notification schema."""
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=1000)
    notification_type: NotificationType
    channels: List[NotificationChannel]
    scheduled_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


class NotificationCreate(NotificationBase):
    """Schema for creating notifications."""
    recipient_id: uuid.UUID
    recipient_type: str  # 'student', 'guardian', 'teacher', 'admin'


class NotificationUpdate(BaseModel):
    """Schema for updating notifications."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=1, max_length=1000)
    channels: Optional[List[NotificationChannel]] = None
    scheduled_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


class NotificationResponse(NotificationBase):
    """Schema for notification response."""
    id: uuid.UUID
    school_id: uuid.UUID
    recipient_id: uuid.UUID
    recipient_type: str
    created_at: datetime
    updated_at: datetime
    sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    delivery_status: Dict[str, str]  # channel -> status

    class Config:
        from_attributes = True


# Conversation Schemas
class ConversationBase(BaseModel):
    """Base conversation schema."""
    subject: str = Field(..., min_length=1, max_length=200)
    participants: List[uuid.UUID]
    is_group: bool = False
    metadata: Optional[Dict[str, Any]] = None


class ConversationCreate(ConversationBase):
    """Schema for creating conversations."""
    created_by: uuid.UUID


class ConversationUpdate(BaseModel):
    """Schema for updating conversations."""
    subject: Optional[str] = Field(None, min_length=1, max_length=200)
    participants: Optional[List[uuid.UUID]] = None
    metadata: Optional[Dict[str, Any]] = None


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""
    id: uuid.UUID
    school_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None
    message_count: int = 0
    unread_count: int = 0

    class Config:
        from_attributes = True


# Direct Message Schemas
class DirectMessageBase(BaseModel):
    """Base direct message schema."""
    content: str = Field(..., min_length=1, max_length=2000)
    message_type: MessageType = MessageType.TEXT
    metadata: Optional[Dict[str, Any]] = None


class DirectMessageCreate(DirectMessageBase):
    """Schema for creating direct messages."""
    conversation_id: uuid.UUID
    sender_id: uuid.UUID
    attachments: Optional[List[uuid.UUID]] = None
    reply_to: Optional[uuid.UUID] = None


class DirectMessageUpdate(BaseModel):
    """Schema for updating direct messages."""
    content: Optional[str] = Field(None, min_length=1, max_length=2000)
    metadata: Optional[Dict[str, Any]] = None


class DirectMessageResponse(DirectMessageBase):
    """Schema for direct message response."""
    id: uuid.UUID
    conversation_id: uuid.UUID
    sender_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    read_by: List[uuid.UUID]
    attachments: List[uuid.UUID]
    reply_to: Optional[uuid.UUID] = None

    class Config:
        from_attributes = True


# Search and Filter Schemas
class TicketSearchRequest(BaseModel):
    """Schema for ticket search."""
    query: Optional[str] = Field(None, max_length=200)
    customer_id: Optional[uuid.UUID] = None
    customer_type: Optional[str] = None
    assigned_to: Optional[uuid.UUID] = None
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    tags: Optional[List[str]] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class MessageSearchRequest(BaseModel):
    """Schema for message search."""
    query: Optional[str] = Field(None, max_length=200)
    ticket_id: Optional[uuid.UUID] = None
    sender_id: Optional[uuid.UUID] = None
    sender_type: Optional[str] = None
    message_type: Optional[MessageType] = None
    is_internal: Optional[bool] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class NotificationSearchRequest(BaseModel):
    """Schema for notification search."""
    query: Optional[str] = Field(None, max_length=200)
    recipient_id: Optional[uuid.UUID] = None
    recipient_type: Optional[str] = None
    notification_type: Optional[NotificationType] = None
    channel: Optional[NotificationChannel] = None
    is_read: Optional[bool] = None
    is_sent: Optional[bool] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class ConversationSearchRequest(BaseModel):
    """Schema for conversation search."""
    query: Optional[str] = Field(None, max_length=200)
    participant_id: Optional[uuid.UUID] = None
    is_group: Optional[bool] = None
    has_unread: Optional[bool] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


# Bulk Operations Schemas
class BulkNotificationCreate(BaseModel):
    """Schema for bulk notification creation."""
    notifications: List[NotificationCreate]


class BulkMessageCreate(BaseModel):
    """Schema for bulk message creation."""
    messages: List[MessageCreate]


# Statistics Schemas
class CommunicationStats(BaseModel):
    """Communication statistics schema."""
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    average_response_time: float  # in hours
    total_messages: int
    total_notifications: int
    sent_notifications: int
    read_notifications: int
    tickets_by_category: Dict[str, int]
    tickets_by_priority: Dict[str, int]


class TicketMetrics(BaseModel):
    """Ticket metrics schema."""
    period_start: date
    period_end: date
    tickets_created: int
    tickets_resolved: int
    tickets_closed: int
    average_resolution_time: float  # in hours
    customer_satisfaction_score: Optional[float] = None
    first_response_time: float  # in hours
    tickets_by_category: Dict[str, int]
    tickets_by_priority: Dict[str, int]


class NotificationMetrics(BaseModel):
    """Notification metrics schema."""
    period_start: date
    period_end: date
    notifications_sent: int
    notifications_read: int
    delivery_rate: float  # percentage
    read_rate: float  # percentage
    channel_performance: Dict[str, Dict[str, int]]  # channel -> {sent, delivered, read}


# Template Schemas
class MessageTemplateBase(BaseModel):
    """Base message template schema."""
    name: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=2000)
    template_type: str  # 'ticket_response', 'notification', 'announcement'
    variables: Optional[List[str]] = Field(default_factory=list)  # Template variables
    is_active: bool = True


class MessageTemplateCreate(MessageTemplateBase):
    """Schema for creating message templates."""
    created_by: uuid.UUID


class MessageTemplateUpdate(BaseModel):
    """Schema for updating message templates."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=1, max_length=2000)
    template_type: Optional[str] = None
    variables: Optional[List[str]] = None
    is_active: Optional[bool] = None


class MessageTemplateResponse(MessageTemplateBase):
    """Schema for message template response."""
    id: uuid.UUID
    school_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    usage_count: int = 0

    class Config:
        from_attributes = True


# Email Schemas
class EmailMessage(BaseModel):
    """Email message schema."""
    to: List[str]
    cc: Optional[List[str]] = None
    bcc: Optional[List[str]] = None
    subject: str
    body: str
    is_html: bool = False
    attachments: Optional[List[str]] = None
    template_id: Optional[uuid.UUID] = None
    template_data: Optional[Dict[str, Any]] = None


class SMSMessage(BaseModel):
    """SMS message schema."""
    to: str
    message: str = Field(..., max_length=1600)
    template_id: Optional[uuid.UUID] = None
    template_data: Optional[Dict[str, Any]] = None


# Attachment Schemas
class AttachmentBase(BaseModel):
    """Base attachment schema."""
    filename: str = Field(..., min_length=1, max_length=255)
    content_type: str = Field(..., min_length=1, max_length=100)
    file_size: int = Field(..., ge=0)
    description: Optional[str] = Field(None, max_length=500)


class AttachmentCreate(AttachmentBase):
    """Schema for creating attachments."""
    uploaded_by: uuid.UUID


class AttachmentResponse(AttachmentBase):
    """Schema for attachment response."""
    id: uuid.UUID
    school_id: uuid.UUID
    uploaded_by: uuid.UUID
    file_path: str
    created_at: datetime
    download_url: str

    class Config:
        from_attributes = True


# Activity Log Schemas
class ActivityLog(BaseModel):
    """Activity log schema."""
    entity_type: str  # 'ticket', 'message', 'notification'
    entity_id: uuid.UUID
    action: str  # 'created', 'updated', 'deleted', 'sent', 'read'
    user_id: uuid.UUID
    user_type: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime


class ActivityLogResponse(BaseModel):
    """Schema for activity log response."""
    id: uuid.UUID
    school_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    action: str
    user_id: uuid.UUID
    user_type: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    class Config:
        from_attributes = True
