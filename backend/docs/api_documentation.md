# SolMaior Backend API Documentation

## Overview

This document provides comprehensive API documentation for the SolMaior Music School Management System backend. The API follows RESTful principles and includes endpoints for all major modules including Schedule, Communication, Reports, Files, and Public Portal.

## Base URL

```
https://api.solmaior.com/api/v1
```

## Authentication

All API endpoints (except public portal endpoints) require JWT authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your_jwt_token>
```

## Response Format

All responses follow a consistent JSON format:

### Success Response
```json
{
  "data": { ... },
  "message": "Operation successful",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Error Response
```json
{
  "error": "Error description",
  "code": "ERROR_CODE",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Paginated Response
```json
{
  "items": [ ... ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 100,
    "pages": 5
  }
}
```

---

## Schedule Module

### Calendar Events

#### Create Calendar Event
```http
POST /api/schedule/calendar-events
Content-Type: application/json

{
  "title": "Piano Lesson - John Doe",
  "description": "Weekly piano lesson for beginner student",
  "event_type": "lesson",
  "start_time": "2024-01-15T10:00:00Z",
  "end_time": "2024-01-15T11:00:00Z",
  "teacher_id": "123e4567-e89b-12d3-a456-426614174000",
  "student_id": "123e4567-e89b-12d3-a456-426614174001",
  "room_id": "123e4567-e89b-12d3-a456-426614174002",
  "course_id": "123e4567-e89b-12d3-a456-426614174003"
}
```

#### Get Calendar Events
```http
GET /api/schedule/calendar-events?page=1&page_size=20&teacher_id=xxx&start_date=2024-01-01&end_date=2024-01-31
```

#### Get Calendar Event by ID
```http
GET /api/schedule/calendar-events/{event_id}
```

#### Update Calendar Event
```http
PUT /api/schedule/calendar-events/{event_id}
Content-Type: application/json

{
  "title": "Updated Lesson Title",
  "start_time": "2024-01-15T11:00:00Z",
  "end_time": "2024-01-15T12:00:00Z"
}
```

#### Delete Calendar Event
```http
DELETE /api/schedule/calendar-events/{event_id}
```

#### Check Event Conflicts
```http
GET /api/schedule/calendar-events/conflicts?teacher_id=xxx&start_time=2024-01-15T10:00:00Z&end_time=2024-01-15T11:00:00Z
```

### Availability

#### Create Availability
```http
POST /api/schedule/availability
Content-Type: application/json

{
  "resource_type": "teacher",
  "resource_id": "123e4567-e89b-12d3-a456-426614174000",
  "day_of_week": 1,
  "start_time": "09:00:00",
  "end_time": "17:00:00",
  "is_available": true,
  "is_recurring": true
}
```

#### Get Availability
```http
GET /api/schedule/availability?resource_type=teacher&resource_id=xxx&day_of_week=1
```

#### Update Availability
```http
PUT /api/schedule/availability/{availability_id}
Content-Type: application/json

{
  "is_available": false,
  "start_time": "10:00:00"
}
```

### Bookings

#### Create Booking
```http
POST /api/schedule/bookings
Content-Type: application/json

{
  "booking_type": "lesson",
  "title": "Trial Piano Lesson",
  "start_time": "2024-01-15T14:00:00Z",
  "end_time": "2024-01-15T15:00:00Z",
  "student_id": "123e4567-e89b-12d3-a456-426614174000",
  "teacher_id": "123e4567-e89b-12d3-a456-426614174001",
  "price": "50.00",
  "currency": "USD"
}
```

#### Get Bookings
```http
GET /api/schedule/bookings?status=pending&student_id=xxx&teacher_id=xxx
```

#### Confirm Booking
```http
POST /api/schedule/bookings/{booking_id}/confirm
```

#### Cancel Booking
```http
POST /api/schedule/bookings/{booking_id}/cancel
Content-Type: application/json

{
  "reason": "Student requested cancellation"
}
```

---

## Communication Module

### Tickets

#### Create Ticket
```http
POST /api/communication/tickets
Content-Type: application/json

{
  "title": "Login Issue",
  "description": "Unable to access student portal",
  "category": "technical",
  "priority": "medium",
  "customer_id": "123e4567-e89b-12d3-a456-426614174000",
  "customer_type": "student",
  "customer_name": "John Doe",
  "customer_email": "john@example.com"
}
```

#### Get Tickets
```http
GET /api/communication/tickets?status=open&priority=high&assigned_to_id=xxx
```

#### Update Ticket
```http
PUT /api/communication/tickets/{ticket_id}
Content-Type: application/json

{
  "status": "in_progress",
  "assigned_to_id": "123e4567-e89b-12d3-a456-426614174001"
}
```

#### Resolve Ticket
```http
POST /api/communication/tickets/{ticket_id}/resolve
Content-Type: application/json

{
  "resolution": "Password reset completed successfully"
}
```

### Messages

#### Create Message
```http
POST /api/communication/messages
Content-Type: application/json

{
  "ticket_id": "123e4567-e89b-12d3-a456-426614174000",
  "content": "I have reset your password. Please try logging in again.",
  "message_type": "text",
  "sender_id": "123e4567-e89b-12d3-a456-426614174001",
  "sender_type": "staff",
  "sender_name": "Support Agent",
  "sender_email": "support@example.com",
  "is_internal": false
}
```

#### Get Ticket Messages
```http
GET /api/communication/tickets/{ticket_id}/messages
```

#### Mark Message as Read
```http
POST /api/communication/messages/{message_id}/read
```

### Notifications

#### Create Notification
```http
POST /api/communication/notifications
Content-Type: application/json

{
  "recipient_id": "123e4567-e89b-12d3-a456-426614174000",
  "recipient_type": "student",
  "recipient_email": "student@example.com",
  "title": "Lesson Reminder",
  "content": "You have a piano lesson scheduled for tomorrow at 10:00 AM",
  "notification_type": "email",
  "channel": "email",
  "scheduled_at": "2024-01-14T18:00:00Z"
}
```

#### Get Notifications
```http
GET /api/communication/notifications?status=pending&recipient_id=xxx
```

#### Send Notification
```http
POST /api/communication/notifications/{notification_id}/send
```

### Conversations

#### Create Conversation
```http
POST /api/communication/conversations
Content-Type: application/json

{
  "title": "Music Theory Discussion",
  "is_group": false,
  "participants": ["123e4567-e89b-12d3-a456-426614174000", "123e4567-e89b-12d3-a456-426614174001"]
}
```

#### Get Conversations
```http
GET /api/communication/conversations?is_group=false
```

#### Send Direct Message
```http
POST /api/communication/conversations/{conversation_id}/messages
Content-Type: application/json

{
  "content": "Can you explain the circle of fifths?",
  "message_type": "text",
  "sender_id": "123e4567-e89b-12d3-a456-426614174000",
  "sender_name": "Student"
}
```

---

## Reports Module

### Report Requests

#### Create Report Request
```http
POST /api/reports/requests
Content-Type: application/json

{
  "name": "Monthly Financial Report",
  "description": "Monthly financial summary for January 2024",
  "report_type": "financial",
  "export_format": "pdf",
  "parameters": {
    "period_start": "2024-01-01",
    "period_end": "2024-01-31",
    "include_charts": true
  },
  "filters": {
    "department": "all",
    "status": "active"
  }
}
```

#### Get Report Requests
```http
GET /api/reports/requests?status=completed&report_type=financial
```

#### Get Report by ID
```http
GET /api/reports/requests/{report_id}
```

#### Download Report
```http
GET /api/reports/requests/{report_id}/download
```

### Financial Reports

#### Generate Financial Report
```http
POST /api/reports/financial
Content-Type: application/json

{
  "report_type": "revenue",
  "period_start": "2024-01-01",
  "period_end": "2024-01-31",
  "group_by": "month",
  "include_charts": true
}
```

#### Get Revenue Trends
```http
GET /api/reports/financial/revenue-trends?period_start=2024-01-01&period_end=2024-12-31&group_by=month
```

#### Get Expense Analysis
```http
GET /api/reports/financial/expense-analysis?period_start=2024-01-01&period_end=2024-12-31
```

### Academic Reports

#### Generate Academic Report
```http
POST /api/reports/academic
Content-Type: application/json

{
  "report_type": "student_performance",
  "period_start": "2024-01-01",
  "period_end": "2024-01-31",
  "group_by": "course",
  "include_charts": true
}
```

#### Get Student Performance
```http
GET /api/reports/academic/student-performance?period_start=2024-01-01&period_end=2024-12-31&course_id=xxx
```

#### Get Attendance Report
```http
GET /api/reports/academic/attendance?period_start=2024-01-01&period_end=2024-12-31
```

### Dashboards

#### Create Dashboard
```http
POST /api/reports/dashboards
Content-Type: application/json

{
  "name": "Executive Dashboard",
  "description": "High-level overview for executives",
  "layout": {
    "columns": 3,
    "rows": 4,
    "widgets": [
      {
        "id": "widget1",
        "type": "chart",
        "position": {"x": 0, "y": 0, "w": 2, "h": 2}
      }
    ]
  },
  "widgets": [
    {
      "id": "widget1",
      "type": "revenue_chart",
      "title": "Monthly Revenue",
      "data_source": "financial"
    }
  ],
  "is_active": true,
  "auto_refresh": true,
  "refresh_interval": 300
}
```

#### Get Dashboards
```http
GET /api/reports/dashboards?is_active=true
```

#### Get Dashboard Data
```http
GET /api/reports/dashboards/{dashboard_id}/data
```

### KPI Definitions

#### Create KPI Definition
```http
POST /api/reports/kpi
Content-Type: application/json

{
  "name": "Student Retention Rate",
  "description": "Percentage of students who continue lessons month over month",
  "category": "academic",
  "formula": "(continuing_students / total_students) * 100",
  "data_source": "enrollments",
  "unit": "percentage",
  "target_value": 85.0,
  "warning_threshold": 75.0,
  "critical_threshold": 65.0
}
```

#### Get KPI Definitions
```http
GET /api/reports/kpi?category=academic&is_active=true
```

#### Calculate KPI Value
```http
POST /api/reports/kpi/{kpi_id}/calculate
```

### Export Requests

#### Create Export Request
```http
POST /api/reports/export
Content-Type: application/json

{
  "name": "Student List Export",
  "export_type": "student_list",
  "data_source": "students",
  "export_format": "excel",
  "filters": {
    "status": "active",
    "enrollment_date": "2024-01-01"
  },
  "columns": ["name", "email", "phone", "enrollment_date", "status"]
}
```

#### Get Export Requests
```http
GET /api/reports/export?status=completed
```

#### Download Export
```http
GET /api/reports/export/{export_id}/download
```

---

## Files Module

### File Upload

#### Upload File
```http
POST /api/files/upload
Content-Type: multipart/form-data

file: <file_data>
file_type: document
category: lesson_material
description: Lesson plan for beginner piano
folder_id: xxx
```

#### Get Files
```http
GET /api/files/?file_type=document&category=lesson_material&page=1&page_size=20
```

#### Get File by ID
```http
GET /api/files/{file_id}
```

#### Update File
```http
PUT /api/files/{file_id}
Content-Type: application/json

{
  "description": "Updated description",
  "category": "reference_material"
}
```

#### Delete File
```http
DELETE /api/files/{file_id}
```

#### Download File
```http
GET /api/files/{file_id}/download
```

#### Share File
```http
POST /api/files/{file_id}/share
Content-Type: application/json

{
  "access_level": "public",
  "can_download": true,
  "can_view": true,
  "shared_with_email": "student@example.com",
  "expires_at": "2024-02-15T23:59:59Z"
}
```

#### Get File Preview
```http
GET /api/files/{file_id}/preview
```

### Materials

#### Create Material
```http
POST /api/files/materials
Content-Type: application/json

{
  "title": "Beginner Piano Lesson Plan",
  "description": "Comprehensive lesson plan for first-time piano students",
  "material_type": "lesson_plan",
  "subject": "Piano",
  "grade_level": "Beginner",
  "content": "Lesson content here...",
  "course_id": "123e4567-e89b-12d3-a456-426614174000",
  "tags": ["piano", "beginner", "lesson_plan"]
}
```

#### Get Materials
```http
GET /api/files/materials?material_type=lesson_plan&subject=Piano&status=published
```

#### Get Material by ID
```http
GET /api/files/materials/{material_id}
```

#### Update Material
```http
PUT /api/files/materials/{material_id}
Content-Type: application/json

{
  "title": "Updated Lesson Plan",
  "status": "published"
}
```

#### Rate Material
```http
POST /api/files/materials/{material_id}/rate
Content-Type: application/json

{
  "rating": 5,
  "review": "Excellent material for beginners!"
}
```

### Folders

#### Create Folder
```http
POST /api/files/folders
Content-Type: application/json

{
  "name": "Piano Materials",
  "description": "All piano-related teaching materials",
  "parent_id": null,
  "access_level": "internal"
}
```

#### Get Folders
```http
GET /api/files/folders?parent_id=xxx&access_level=internal
```

#### Get Folder Contents
```http
GET /api/files/folders/{folder_id}/contents?page=1&page_size=20
```

#### Update Folder
```http
PUT /api/files/folders/{folder_id}
Content-Type: application/json

{
  "name": "Updated Folder Name",
  "access_level": "public"
}
```

#### Delete Folder
```http
DELETE /api/files/folders/{folder_id}
```

---

## Public Portal Module

### Public Pages

#### Create Public Page
```http
POST /api/public/pages
Content-Type: application/json

{
  "title": "About Us",
  "slug": "about-us",
  "content": "<h1>About Our Music School</h1><p>We provide quality music education.</p>",
  "page_type": "about",
  "meta_title": "About Us - Music School",
  "meta_description": "Learn about our music school and programs",
  "show_in_menu": true,
  "menu_order": 2
}
```

#### Get Public Pages
```http
GET /api/public/pages?page_type=about&is_published=true
```

#### Get Page by Slug
```http
GET /api/public/pages/slug/{slug}
```

#### Update Public Page
```http
PUT /api/public/pages/{page_id}
Content-Type: application/json

{
  "title": "Updated About Us",
  "content": "<h1>Updated content</h1>",
  "is_published": true
}
```

### Content Blocks

#### Create Content Block
```http
POST /api/public/pages/{page_id}/blocks
Content-Type: application/json

{
  "block_type": "text",
  "title": "Welcome Section",
  "content": "<p>Welcome to our music school!</p>",
  "order_index": 1,
  "column_span": 12,
  "is_full_width": false
}
```

#### Get Page Content Blocks
```http
GET /api/public/pages/{page_id}/blocks
```

#### Update Content Block
```http
PUT /api/public/content-blocks/{block_id}
Content-Type: application/json

{
  "title": "Updated Section",
  "content": "<p>Updated content</p>",
  "order_index": 2
}
```

#### Delete Content Block
```http
DELETE /api/public/content-blocks/{block_id}
```

### Testimonials

#### Create Testimonial
```http
POST /api/public/testimonials
Content-Type: application/json

{
  "customer_name": "John Doe",
  "customer_email": "john@example.com",
  "customer_role": "Parent",
  "testimonial_text": "Excellent music school! My child loves the lessons.",
  "rating": 5
}
```

#### Get Testimonials
```http
GET /api/public/testimonials?is_published=true&is_featured=true
```

#### Update Testimonial
```http
PUT /api/public/testimonials/{testimonial_id}
Content-Type: application/json

{
  "is_published": true,
  "is_featured": true
}
```

### Events

#### Get Public Events
```http
GET /api/public/events?is_published=true&start_date=2024-01-01&end_date=2024-12-31
```

#### Get Event by Slug
```http
GET /api/public/events/slug/{slug}
```

#### Register for Event
```http
POST /api/public/events/{event_id}/register
Content-Type: application/json

{
  "first_name": "Jane",
  "last_name": "Smith",
  "email": "jane@example.com",
  "phone": "+1234567890",
  "company": "ABC Company",
  "job_title": "Music Teacher",
  "message": "Looking forward to attending!"
}
```

#### Get Event Registrations
```http
GET /api/public/events/{event_id}/registrations?status=registered
```

### Contact Form

#### Submit Contact Form
```http
POST /api/public/contact
Content-Type: application/json

{
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "subject": "Information Request",
  "message": "I would like to know more about your music programs.",
  "contact_reason": "general"
}
```

#### Get Contact Submissions
```http
GET /api/public/contact/submissions?status=new&assigned_to_id=xxx
```

#### Update Contact Submission
```http
PUT /api/public/contact/{submission_id}
Content-Type: application/json

{
  "status": "in_progress",
  "assigned_to_id": "123e4567-e89b-12d3-a456-426614174001",
  "notes": "Contacted via phone, interested in piano lessons"
}
```

### Leads

#### Create Lead
```http
POST /api/public/leads
Content-Type: application/json

{
  "first_name": "Sarah",
  "last_name": "Johnson",
  "email": "sarah@example.com",
  "phone": "+1234567890",
  "source": "website",
  "interests": ["piano", "guitar"],
  "course_interests": ["beginner_piano", "music_theory"]
}
```

#### Get Leads
```http
GET /api/public/leads?status=new&source=website
```

#### Update Lead
```http
PUT /api/public/leads/{lead_id}
Content-Type: application/json

{
  "status": "contacted",
  "lead_score": 25,
  "next_follow_up": "2024-01-20T10:00:00Z",
  "assigned_to_id": "123e4567-e89b-12d3-a456-426614174001"
}
```

### Newsletter

#### Subscribe to Newsletter
```http
POST /api/public/newsletter/subscribe
Content-Type: application/json

{
  "email": "newsletter@example.com",
  "first_name": "Mike",
  "last_name": "Wilson",
  "interests": ["music_education", "events"]
}
```

#### Get Newsletter Subscribers
```http
GET /api/public/newsletter/subscribers?is_active=true
```

#### Unsubscribe from Newsletter
```http
POST /api/public/newsletter/unsubscribe
Content-Type: application/json

{
  "unsubscribe_token": "token_abc123",
  "reason": "No longer interested"
}
```

### Search

#### Public Search
```http
GET /api/public/search?query=music lessons&search_type=all&page=1&page_size=20
```

### Analytics

#### Get Site Analytics
```http
GET /api/public/analytics/site?period_start=2024-01-01&period_end=2024-01-31
```

#### Get Page Analytics
```http
GET /api/public/analytics/pages/{page_id}?period_start=2024-01-01&period_end=2024-01-31
```

#### Get Lead Analytics
```http
GET /api/public/analytics/leads?period_start=2024-01-01&period_end=2024-01-31
```

---

## Error Codes

| Code | Description |
|------|-------------|
| 400 | Bad Request - Invalid input data |
| 401 | Unauthorized - Missing or invalid authentication |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found - Resource does not exist |
| 409 | Conflict - Resource conflict |
| 422 | Unprocessable Entity - Validation failed |
| 429 | Too Many Requests - Rate limit exceeded |
| 500 | Internal Server Error - Server error |
| 503 | Service Unavailable - Service temporarily down |

## Rate Limiting

API requests are rate-limited to prevent abuse:
- Standard endpoints: 100 requests per minute
- Upload endpoints: 10 requests per minute
- Export endpoints: 5 requests per minute

## SDK Examples

### Python SDK Example
```python
from solmaior_client import SolMaiorClient

client = SolMaiorClient(
    base_url='https://api.solmaior.com/api/v1',
    api_key='your_jwt_token'
)

# Create a calendar event
event = client.schedule.create_event({
    'title': 'Piano Lesson',
    'event_type': 'lesson',
    'start_time': '2024-01-15T10:00:00Z',
    'end_time': '2024-01-15T11:00:00Z',
    'teacher_id': 'teacher-uuid',
    'student_id': 'student-uuid'
})

# Get student performance report
report = client.reports.generate_academic_report({
    'report_type': 'student_performance',
    'period_start': '2024-01-01',
    'period_end': '2024-01-31'
})
```

### JavaScript SDK Example
```javascript
import { SolMaiorClient } from '@solmaior/client';

const client = new SolMaiorClient({
  baseURL: 'https://api.solmaior.com/api/v1',
  apiKey: 'your_jwt_token'
});

// Upload a file
const file = await client.files.upload({
  file: fileInput.files[0],
  fileType: 'document',
  category: 'lesson_material'
});

// Create a contact form submission
const submission = await client.publicPortal.submitContactForm({
  firstName: 'John',
  lastName: 'Doe',
  email: 'john@example.com',
  subject: 'Information Request',
  message: 'I would like to know more about your programs.'
});
```

## Webhooks

Configure webhooks to receive real-time notifications about events:

### Supported Events
- `calendar.event.created`
- `calendar.event.updated`
- `calendar.event.deleted`
- `booking.created`
- `booking.confirmed`
- `booking.cancelled`
- `ticket.created`
- `ticket.resolved`
- `message.created`
- `file.uploaded`
- `report.completed`

### Webhook Configuration
```http
POST /api/webhooks
Content-Type: application/json

{
  "url": "https://your-app.com/webhooks/solmaior",
  "events": ["booking.created", "ticket.created"],
  "secret": "your_webhook_secret"
}
```

### Webhook Payload Example
```json
{
  "event": "booking.created",
  "data": {
    "booking_id": "123e4567-e89b-12d3-a456-426614174000",
    "status": "pending",
    "student_id": "123e4567-e89b-12d3-a456-426614174001",
    "teacher_id": "123e4567-e89b-12d3-a456-426614174002"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Support

For API support and questions:
- Email: api-support@solmaior.com
- Documentation: https://docs.solmaior.com
- Status Page: https://status.solmaior.com
