"""Unit tests for InvoiceService."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest

from solmaior_backend.services.invoice_service import InvoiceService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

pytest_plugins = ["tests.fixtures.financial_fixtures"]


class TestInvoiceService:
    """Test cases for InvoiceService."""

    def test_create_invoice(self, app, tenant_context, student):
        """Test creating an invoice with items."""
        service = InvoiceService()
        
        items = [
            {"description": "Monthly tuition", "quantity": 1, "unit_price": "299.90"},
            {"description": "Material fee", "quantity": 1, "unit_price": "50.00"},
        ]
        
        invoice = service.create_invoice(
            student_id=student.id,
            invoice_number="INV-2025-000001",
            issue_date=date.today(),
            due_date=date.today() + timedelta(days=15),
            items=items,
            discount=Decimal("0.00"),
            taxes=Decimal("0.00"),
        )
        
        assert invoice.id is not None
        assert invoice.invoice_number == "INV-2025-000001"
        assert invoice.subtotal == Decimal("349.90")
        assert invoice.total == Decimal("349.90")

    def test_create_invoice_invalid_dates(self, app, tenant_context, student):
        """Test creating invoice with invalid dates fails."""
        service = InvoiceService()
        
        items = [{"description": "Test", "quantity": 1, "unit_price": "100.00"}]
        
        with pytest.raises(ValidationError, match="Due date must be on or after issue date"):
            service.create_invoice(
                student_id=student.id,
                invoice_number="INV-TEST",
                issue_date=date.today(),
                due_date=date.today() - timedelta(days=1),
                items=items,
            )

    def test_create_invoice_no_items(self, app, tenant_context, student):
        """Test creating invoice without items fails."""
        service = InvoiceService()
        
        with pytest.raises(ValidationError, match="Invoice must have at least one item"):
            service.create_invoice(
                student_id=student.id,
                invoice_number="INV-TEST",
                issue_date=date.today(),
                due_date=date.today() + timedelta(days=15),
                items=[],
            )

    def test_mark_invoice_sent(self, app, tenant_context, invoice):
        """Test marking invoice as sent."""
        service = InvoiceService()
        
        sent = service.mark_invoice_sent(invoice.id)
        
        assert sent.status == "sent"

    def test_mark_invoice_paid(self, app, tenant_context, invoice):
        """Test marking invoice as paid."""
        service = InvoiceService()
        
        paid = service.mark_invoice_paid(invoice.id)
        
        assert paid.status == "paid"

    def test_mark_invoice_overdue(self, app, tenant_context, invoice):
        """Test marking invoice as overdue."""
        service = InvoiceService()
        
        overdue = service.mark_invoice_overdue(invoice.id)
        
        assert overdue.status == "overdue"

    def test_cancel_invoice(self, app, tenant_context, invoice):
        """Test cancelling an invoice."""
        service = InvoiceService()
        
        cancelled = service.cancel_invoice(invoice.id)
        
        assert cancelled.status == "cancelled"

    def test_generate_invoice_number(self, app, tenant_context):
        """Test generating unique invoice number."""
        service = InvoiceService()
        
        number = service.generate_invoice_number()
        
        assert number.startswith("INV-2025-")
        assert len(number) >= 14

    def test_get_invoice_stats(self, app, tenant_context, invoice):
        """Test getting invoice statistics."""
        service = InvoiceService()
        
        stats = service.get_invoice_stats()
        
        assert "total_invoices" in stats
        assert "draft_count" in stats
        assert "total_amount" in stats
        assert stats["total_invoices"] >= 1

    def test_list_invoice_items(self, app, tenant_context, invoice, invoice_item):
        """Test listing invoice items."""
        service = InvoiceService()

        items = service.list_invoice_items(invoice.id)

        assert len(items) >= 1
        assert items[0].invoice_id == invoice.id

    def test_generate_pdf(self, app, tenant_context, invoice):
        """Test generating PDF for invoice."""
        service = InvoiceService()

        pdf_data = service.generate_pdf(invoice.id)

        assert isinstance(pdf_data, bytes)
        assert len(pdf_data) > 0
        # PDF should start with %PDF
        assert pdf_data.startswith(b'%PDF')

    @patch('solmaior_backend.services.invoice_service.send_email')
    def test_send_by_email(self, mock_send_email, app, tenant_context, invoice):
        """Test sending invoice by email."""
        service = InvoiceService()

        # Test sending to a recipient
        service.send_by_email(invoice.id, "test@example.com")

        # Verify email was sent
        mock_send_email.assert_called_once()
        call_args = mock_send_email.call_args[0][0]  # Get the EmailMessage
        assert call_args.subject.startswith("Invoice")
        assert "test@example.com" in call_args.recipients
        assert invoice.invoice_number in call_args.body

        # Invoice should be marked as sent if it was draft
        if invoice.status == "draft":
            invoice.refresh()  # Reload from DB
            assert invoice.status == "sent"
