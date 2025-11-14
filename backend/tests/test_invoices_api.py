"""Integration tests for Invoices API."""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest

pytest_plugins = ["tests.fixtures.financial_fixtures"]


class TestInvoicesAPI:
    """Integration tests for invoices endpoints."""

    def test_list_invoices(self, client, tenant_headers, invoice):
        """Test GET /api/invoices/."""
        response = client.get(
            "/api/invoices/",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert "items" in data
        assert data["total"] >= 1

    def test_create_invoice(self, client, tenant_headers, student):
        """Test POST /api/invoices/."""
        response = client.post(
            "/api/invoices/",
            headers=tenant_headers(),
            json={
                "student_id": str(student.id),
                "invoice_number": "INV-2025-TEST01",
                "issue_date": str(date.today()),
                "due_date": str(date.today() + timedelta(days=15)),
                "items": [
                    {
                        "description": "Monthly tuition",
                        "quantity": 1,
                        "unit_price": 299.90,
                    }
                ],
                "discount": 0,
                "taxes": 0,
            },
        )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert data["invoice_number"] == "INV-2025-TEST01"
        assert "items" in data

    def test_create_invoice_auto_number(self, client, tenant_headers, student):
        """Test POST /api/invoices/ with auto-generated invoice number."""
        response = client.post(
            "/api/invoices/",
            headers=tenant_headers(),
            json={
                "student_id": str(student.id),
                "issue_date": str(date.today()),
                "due_date": str(date.today() + timedelta(days=15)),
                "items": [
                    {
                        "description": "Monthly tuition",
                        "quantity": 1,
                        "unit_price": 299.90,
                    }
                ],
                "discount": 0,
                "taxes": 0,
            },
        )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert "invoice_number" in data
        assert data["invoice_number"].startswith("INV-")
        assert "items" in data

    def test_get_invoice(self, client, tenant_headers, invoice):
        """Test GET /api/invoices/{id}."""
        response = client.get(
            f"/api/invoices/{invoice.id}",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["id"] == str(invoice.id)

    def test_get_invoice_by_number(self, client, tenant_headers, invoice):
        """Test GET /api/invoices/by-number/{number}."""
        response = client.get(
            f"/api/invoices/by-number/{invoice.invoice_number}",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["invoice_number"] == invoice.invoice_number

    def test_mark_invoice_sent(self, client, tenant_headers, invoice):
        """Test POST /api/invoices/{id}/send."""
        response = client.post(
            f"/api/invoices/{invoice.id}/send",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert "message" in data

    def test_mark_invoice_paid(self, client, tenant_headers, invoice):
        """Test POST /api/invoices/{id}/mark-paid."""
        response = client.post(
            f"/api/invoices/{invoice.id}/mark-paid",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "paid"

    def test_cancel_invoice(self, client, tenant_headers, invoice):
        """Test POST /api/invoices/{id}/cancel."""
        response = client.post(
            f"/api/invoices/{invoice.id}/cancel",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "cancelled"

    def test_generate_invoice_number(self, client, tenant_headers):
        """Test POST /api/invoices/generate-number."""
        response = client.post(
            "/api/invoices/generate-number",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert "invoice_number" in data
        assert data["invoice_number"].startswith("INV-")

    def test_get_invoice_stats(self, client, tenant_headers, invoice):
        """Test GET /api/invoices/stats."""
        response = client.get(
            "/api/invoices/stats",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert "total_invoices" in data
        assert "draft_count" in data
        assert data["total_invoices"] >= 1
