# 🌐 API Endpoints Documentation

## ✅ Status: Endpoints Críticos Implementados

### Fase 1 - Fundação Financeira: 26 endpoints

---

## 📦 Subscriptions API

**Base URL**: `/api/subscriptions`

### Payment Plans (4 endpoints)

#### 1. List Payment Plans
```http
GET /api/subscriptions/payment-plans
```
**Query Parameters**:
- `is_active` (boolean, optional) - Filter by active status
- `page` (int, default: 1) - Page number
- `per_page` (int, default: 50) - Items per page

**Response**: `PaymentPlanListResponse`

---

#### 2. Create Payment Plan
```http
POST /api/subscriptions/payment-plans
```
**Body**: `PaymentPlanCreate`
```json
{
  "name": "Basic Plan",
  "amount": 299.90,
  "billing_cycle": "monthly",
  "description": "Basic monthly subscription",
  "setup_fee": 50.00,
  "is_active": true
}
```

**Response**: `PaymentPlanResponse` (201)

---

#### 3. Get Payment Plan
```http
GET /api/subscriptions/payment-plans/{plan_id}
```

**Response**: `PaymentPlanResponse`

---

#### 4. Update Payment Plan
```http
PUT /api/subscriptions/payment-plans/{plan_id}
```
**Body**: `PaymentPlanUpdate`

**Response**: `PaymentPlanResponse`

---

### Subscriptions (10 endpoints)

#### 5. List Subscriptions
```http
GET /api/subscriptions/
```
**Query Parameters**:
- `student_id` (UUID, optional) - Filter by student
- `status` (string, optional) - Filter by status
- `page` (int, default: 1)
- `per_page` (int, default: 50)

**Response**: `SubscriptionListResponse`

---

#### 6. Create Subscription
```http
POST /api/subscriptions/
```
**Body**: `SubscriptionCreate`
```json
{
  "student_id": "uuid",
  "contract_id": "uuid",
  "plan_id": "uuid",
  "amount": 299.90,
  "start_date": "2025-01-01",
  "billing_cycle": "monthly",
  "trial_end_date": "2025-01-15",
  "auto_renew": true
}
```

**Response**: `SubscriptionResponse` (201)

---

#### 7. Get Subscription
```http
GET /api/subscriptions/{subscription_id}
```

**Response**: `SubscriptionResponse`

---

#### 8. Update Subscription
```http
PUT /api/subscriptions/{subscription_id}
```
**Body**: `SubscriptionUpdate`

**Response**: `SubscriptionResponse`

---

#### 9. Activate Subscription
```http
POST /api/subscriptions/{subscription_id}/activate
```

**Response**: `SubscriptionResponse`

---

#### 10. Suspend Subscription
```http
POST /api/subscriptions/{subscription_id}/suspend
```
**Body**: `SubscriptionSuspendRequest`
```json
{
  "reason": "Student requested temporary suspension"
}
```

**Response**: `SubscriptionResponse`

---

#### 11. Resume Subscription
```http
POST /api/subscriptions/{subscription_id}/resume
```

**Response**: `SubscriptionResponse`

---

#### 12. Cancel Subscription
```http
POST /api/subscriptions/{subscription_id}/cancel
```
**Body**: `SubscriptionCancelRequest`
```json
{
  "reason": "Student leaving the school",
  "immediate": false
}
```

**Response**: `SubscriptionResponse`

---

#### 13. Generate Payment
```http
POST /api/subscriptions/{subscription_id}/generate-payment
```

**Response**: Payment info (201)
```json
{
  "message": "Payment generated successfully",
  "payment_id": "uuid",
  "amount": "299.90",
  "due_date": "2025-02-01"
}
```

---

#### 14. Process Due Subscriptions (Batch)
```http
POST /api/subscriptions/process-due
```
**Query Parameters**:
- `target_date` (date, optional) - Target date for processing

**Response**: Batch processing result
```json
{
  "message": "Processed 25 subscriptions",
  "payments_generated": 25,
  "payment_ids": ["uuid1", "uuid2", ...]
}
```

---

## 💰 Invoices API

**Base URL**: `/api/invoices`

### Invoice Management (12 endpoints)

#### 1. List Invoices
```http
GET /api/invoices/
```
**Query Parameters**:
- `student_id` (UUID, optional)
- `status` (string, optional) - draft, sent, paid, overdue, cancelled
- `start_date` (date, optional)
- `end_date` (date, optional)
- `page` (int, default: 1)
- `per_page` (int, default: 50)

**Response**: `InvoiceListResponse`

---

#### 2. Create Invoice
```http
POST /api/invoices/
```
**Body**: `InvoiceCreate`
```json
{
  "student_id": "uuid",
  "invoice_number": "INV-2025-000001",
  "issue_date": "2025-01-01",
  "due_date": "2025-01-15",
  "items": [
    {
      "description": "Monthly tuition - Piano",
      "quantity": 1,
      "unit_price": 299.90
    },
    {
      "description": "Material fee",
      "quantity": 1,
      "unit_price": 50.00
    }
  ],
  "discount": 0.00,
  "taxes": 0.00,
  "notes": "Payment via bank transfer"
}
```

**Response**: `InvoiceWithItems` (201)

---

#### 3. Get Invoice
```http
GET /api/invoices/{invoice_id}
```

**Response**: `InvoiceWithItems` (includes items)

---

#### 4. Get Invoice by Number
```http
GET /api/invoices/by-number/{invoice_number}
```

**Response**: `InvoiceWithItems`

---

#### 5. Update Invoice
```http
PUT /api/invoices/{invoice_id}
```
**Body**: `InvoiceUpdate`

**Response**: `InvoiceResponse`

---

#### 6. Send Invoice
```http
POST /api/invoices/{invoice_id}/send
```
**Body** (optional): `InvoiceSendRequest`

**Response**: Success message with invoice

---

#### 7. Mark Invoice as Paid
```http
POST /api/invoices/{invoice_id}/mark-paid
```
**Body** (optional):
```json
{
  "payment_id": "uuid"
}
```

**Response**: `InvoiceResponse`

---

#### 8. Mark Invoice as Overdue
```http
POST /api/invoices/{invoice_id}/mark-overdue
```

**Response**: `InvoiceResponse`

---

#### 9. Cancel Invoice
```http
POST /api/invoices/{invoice_id}/cancel
```

**Response**: `InvoiceResponse`

---

#### 10. Process Overdue Invoices (Batch)
```http
POST /api/invoices/process-overdue
```

**Response**: Batch processing result
```json
{
  "message": "Processed 15 overdue invoices",
  "invoices_count": 15,
  "invoice_ids": ["uuid1", "uuid2", ...]
}
```

---

#### 11. Generate Invoice Number
```http
POST /api/invoices/generate-number
```
**Query Parameters**:
- `prefix` (string, default: "INV") - Invoice number prefix

**Response**:
```json
{
  "invoice_number": "INV-2025-000042"
}
```

---

#### 12. Get Invoice Statistics
```http
GET /api/invoices/stats
```
**Query Parameters**:
- `start_date` (date, optional)
- `end_date` (date, optional)

**Response**: `InvoiceStats`
```json
{
  "total_invoices": 150,
  "draft_count": 10,
  "sent_count": 20,
  "paid_count": 100,
  "overdue_count": 15,
  "cancelled_count": 5,
  "total_amount": 45000.00,
  "paid_amount": 30000.00,
  "pending_amount": 10000.00,
  "overdue_amount": 5000.00
}
```

---

## 🔒 Authentication & Authorization

**All endpoints require authentication** except public validation endpoints.

### Authentication Header:
```http
Authorization: Bearer {token}
```

### Multi-tenancy:
All endpoints automatically filter by `school_id` from the authenticated user's context.

---

## 📝 Common Response Codes

| Code | Description |
|------|-------------|
| 200 | OK - Request successful |
| 201 | Created - Resource created successfully |
| 400 | Bad Request - Invalid input |
| 401 | Unauthorized - Authentication required |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found - Resource not found |
| 422 | Validation Error - Input validation failed |
| 500 | Internal Server Error |

---

## 🔄 Common Patterns

### Pagination:
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "per_page": 50,
  "pages": 2
}
```

### Error Response:
```json
{
  "detail": "Error message",
  "errors": [...]  // For validation errors
}
```

---

## 🚀 Next Steps - Pending Endpoints

### Waitlist API (~9 endpoints)
- List entries
- Add to waitlist
- Mark available
- Convert to enrollment
- Cancel entry
- Expire old entries
- Find available slots
- Statistics

### Renewals API (~10 endpoints)
- Create renewal
- Batch create renewals
- List renewals
- Confirm renewal
- Decline renewal
- Send reminder
- Expire old renewals
- Statistics
- Projections

### Recitals API (~10 endpoints)
- CRUD recitals
- Publish/open/close registrations
- Register participant
- List participants
- Confirm/decline participation
- Mark payment paid
- Statistics

### Reschedules API (~6 endpoints)
- Create reschedule request
- List requests
- Approve request
- Decline request
- Statistics

### Certificates API (~6 endpoints)
- Create certificate
- List certificates
- Validate certificate (public)
- Regenerate PDF
- Statistics

### Educational Materials API (~12 endpoints)
- CRUD materials
- Track download
- Check access
- Create purchase
- List purchases
- CRUD public resources
- Track view
- Statistics

---

## 📊 Implementation Status

| Module | Endpoints Implemented | Total Estimated |
|--------|----------------------|-----------------|
| **Subscriptions** | ✅ 14/14 | 14 |
| **Invoices** | ✅ 12/12 | 12 |
| **Waitlist** | ⏳ 0/9 | 9 |
| **Renewals** | ⏳ 0/10 | 10 |
| **Recitals** | ⏳ 0/10 | 10 |
| **Reschedules** | ⏳ 0/6 | 6 |
| **Certificates** | ⏳ 0/6 | 6 |
| **Materials** | ⏳ 0/12 | 12 |
| **TOTAL** | **26/79** | **79** |

**Progress**: 33% of new endpoints implemented

---

## ✅ Testing

### Manual Testing with cURL:

**List subscriptions**:
```bash
curl -X GET "http://localhost:5000/api/subscriptions/" \
  -H "Authorization: Bearer {token}"
```

**Create subscription**:
```bash
curl -X POST "http://localhost:5000/api/subscriptions/" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "uuid",
    "contract_id": "uuid",
    "plan_id": "uuid",
    "amount": 299.90,
    "start_date": "2025-01-01",
    "billing_cycle": "monthly"
  }'
```

**Create invoice**:
```bash
curl -X POST "http://localhost:5000/api/invoices/" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "uuid",
    "invoice_number": "INV-2025-000001",
    "issue_date": "2025-01-01",
    "due_date": "2025-01-15",
    "items": [
      {
        "description": "Monthly tuition",
        "quantity": 1,
        "unit_price": 299.90
      }
    ]
  }'
```

---

## 🎯 Ready for End-to-End Testing!

Com os endpoints de **Subscriptions** e **Invoices** implementados, já é possível testar o fluxo completo:

1. ✅ Criar Payment Plan
2. ✅ Criar Subscription para aluno
3. ✅ Ativar Subscription
4. ✅ Gerar Payment automaticamente
5. ✅ Criar Invoice com itens
6. ✅ Marcar Invoice como paid
7. ✅ Processar subscriptions vencidas em batch
8. ✅ Obter estatísticas de faturamento

**Stack completa funcionando end-to-end!** 🚀
