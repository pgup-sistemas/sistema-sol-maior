# SolMaior API Documentation

This directory contains comprehensive API documentation for the SolMaior Music School Management System.

## Documentation Files

### 📄 [API Documentation](./api_documentation.md)
Complete API reference with detailed endpoint descriptions, request/response examples, and usage guidelines.

### 🔧 [OpenAPI Specification](./openapi.json)
Machine-readable OpenAPI 3.0 specification for integration with API documentation tools and code generation.

## Quick Start

### 1. Authentication
All API endpoints require JWT authentication. Include the token in the Authorization header:

```bash
Authorization: Bearer <your_jwt_token>
```

### 2. Base URL
```
https://api.solmaior.com/api/v1
```

### 3. Making API Calls

#### Example: Create a Calendar Event
```bash
curl -X POST "https://api.solmaior.com/api/v1/schedule/calendar-events" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Piano Lesson - John Doe",
    "event_type": "lesson",
    "start_time": "2024-01-15T10:00:00Z",
    "end_time": "2024-01-15T11:00:00Z",
    "teacher_id": "123e4567-e89b-12d3-a456-426614174000",
    "student_id": "123e4567-e89b-12d3-a456-426614174001"
  }'
```

#### Example: Upload a File
```bash
curl -X POST "https://api.solmaior.com/api/v1/files/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@lesson_plan.pdf" \
  -F "file_type=document" \
  -F "category=lesson_material"
```

## API Modules

### 📅 Schedule Module
Manage calendar events, teacher availability, and student bookings.

**Key Features:**
- Create and manage calendar events
- Set teacher and room availability
- Handle lesson bookings and confirmations
- Conflict detection and resolution

**Main Endpoints:**
- `POST /schedule/calendar-events` - Create event
- `GET /schedule/calendar-events` - List events
- `POST /schedule/bookings` - Create booking
- `GET /schedule/availability` - Get availability

### 💬 Communication Module
Handle customer support tickets, messages, and notifications.

**Key Features:**
- Create and manage support tickets
- Send and receive messages
- Send notifications (email, SMS, push)
- Manage conversations

**Main Endpoints:**
- `POST /communication/tickets` - Create ticket
- `GET /communication/tickets` - List tickets
- `POST /communication/messages` - Send message
- `POST /communication/notifications` - Send notification

### 📁 Files Module
Upload, organize, and share files and materials.

**Key Features:**
- File upload and storage
- Folder organization
- Material management
- File sharing and access control

**Main Endpoints:**
- `POST /files/upload` - Upload file
- `GET /files/` - List files
- `POST /files/materials` - Create material
- `GET /files/folders` - List folders

### 🌐 Public Portal Module
Manage public-facing content and user interactions.

**Key Features:**
- Create and manage public pages
- Handle contact form submissions
- Newsletter subscriptions
- Event registrations

**Main Endpoints:**
- `POST /public/pages` - Create page
- `GET /public/pages` - List pages
- `POST /public/contact` - Submit contact form
- `POST /public/newsletter/subscribe` - Subscribe newsletter

## Response Format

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

## SDK and Integration

### Python SDK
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
    'end_time': '2024-01-15T11:00:00Z'
})
```

### JavaScript SDK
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
```

## Webhooks

Configure webhooks to receive real-time notifications about events:

### Supported Events
- `calendar.event.created`
- `calendar.event.updated`
- `booking.created`
- `booking.confirmed`
- `ticket.created`
- `ticket.resolved`
- `message.created`
- `file.uploaded`

### Webhook Configuration
```bash
curl -X POST "https://api.solmaior.com/api/v1/webhooks" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-app.com/webhooks/solmaior",
    "events": ["booking.created", "ticket.created"],
    "secret": "your_webhook_secret"
  }'
```

## Testing

### Postman Collection
Import the OpenAPI specification into Postman for easy testing:
1. Open Postman
2. Click "Import"
3. Select "Link" and paste the OpenAPI JSON URL
4. The collection will be automatically generated

### Swagger UI
View interactive API documentation:
1. Go to [Swagger Editor](https://editor.swagger.io/)
2. Paste the contents of `openapi.json`
3. View and test endpoints directly

## Development

### Local Development Server
```
http://localhost:5000/api/v1
```

### Environment Variables
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `JWT_SECRET_KEY` - JWT signing key
- `FLASK_SECRET_KEY` - Flask application secret

## Support

For API support and questions:
- **Email:** api-support@solmaior.com
- **Documentation:** https://docs.solmaior.com
- **Status Page:** https://status.solmaior.com
- **GitHub Issues:** https://github.com/solmaior/backend/issues

## Changelog

### v1.0.0 (2024-01-15)
- Initial API release
- Schedule module endpoints
- Communication module endpoints
- Files module endpoints
- Public portal module endpoints
- OpenAPI 3.0 specification
- Comprehensive documentation

---

## Contributing

When contributing to the API documentation:

1. **Update OpenAPI spec first** - Always update `openapi.json` with any API changes
2. **Regenerate documentation** - Use the OpenAPI spec to update `api_documentation.md`
3. **Test endpoints** - Verify all examples work correctly
4. **Version control** - Document breaking changes in the changelog

### Documentation Tools

- **Swagger Editor**: https://editor.swagger.io/
- **OpenAPI Generator**: https://openapi-generator.tech/
- **Postman**: For API testing and collection generation
- **Insomnia**: Alternative API client with OpenAPI support

---

*Last updated: January 15, 2024*
