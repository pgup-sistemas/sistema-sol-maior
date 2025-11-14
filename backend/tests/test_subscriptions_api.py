"""Integration tests for Subscriptions API."""

from __future__ import annotations

from decimal import Decimal
import json

import pytest

pytest_plugins = ["tests.fixtures.financial_fixtures"]


class TestSubscriptionsAPI:
    """Integration tests for subscriptions endpoints."""

    def test_list_payment_plans(self, client, tenant_headers, payment_plan):
        """Test GET /api/subscriptions/payment-plans."""
        response = client.get(
            "/api/subscriptions/payment-plans",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert "items" in data
        assert data["total"] >= 1

    def test_create_payment_plan(self, client, tenant_headers):
        """Test POST /api/subscriptions/payment-plans."""
        response = client.post(
            "/api/subscriptions/payment-plans",
            headers=tenant_headers(),
            json={
                "name": "Test Plan",
                "amount": 299.90,
                "billing_cycle": "monthly",
                "setup_fee": 50.00,
                "is_active": True,
            },
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data["name"] == "Test Plan"
        assert float(data["amount"]) == 299.90

    def test_get_payment_plan(self, client, tenant_headers, payment_plan):
        """Test GET /api/subscriptions/payment-plans/{id}."""
        response = client.get(
            f"/api/subscriptions/payment-plans/{payment_plan.id}",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["id"] == str(payment_plan.id)

    def test_list_subscriptions(self, client, tenant_headers, subscription):
        """Test GET /api/subscriptions/."""
        response = client.get(
            "/api/subscriptions/",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert "items" in data
        assert data["total"] >= 1

    def test_create_subscription(
        self,
        client,
        tenant_headers,
        student,
        contract,
        payment_plan,
    ):
        """Test POST /api/subscriptions/."""
        response = client.post(
            "/api/subscriptions/",
            headers=tenant_headers(),
            json={
                "student_id": str(student.id),
                "contract_id": str(contract.id),
                "plan_id": str(payment_plan.id),
                "amount": 299.90,
                "start_date": "2025-01-01",
                "billing_cycle": "monthly",
                "auto_renew": True,
            },
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data["status"] == "pending"

    def test_activate_subscription(self, client, tenant_headers, subscription):
        """Test POST /api/subscriptions/{id}/activate."""
        response = client.post(
            f"/api/subscriptions/{subscription.id}/activate",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "active"

    def test_suspend_subscription(self, client, tenant_headers, subscription):
        """Test POST /api/subscriptions/{id}/suspend."""
        # Activate first
        client.post(
            f"/api/subscriptions/{subscription.id}/activate",
            headers=tenant_headers(),
        )
        
        # Then suspend
        response = client.post(
            f"/api/subscriptions/{subscription.id}/suspend",
            headers=tenant_headers(),
            json={"reason": "Test suspension"},
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "suspended"

    def test_resume_subscription(self, client, tenant_headers, subscription):
        """Test POST /api/subscriptions/{id}/resume."""
        # Activate and suspend first
        client.post(
            f"/api/subscriptions/{subscription.id}/activate",
            headers=tenant_headers(),
        )
        client.post(
            f"/api/subscriptions/{subscription.id}/suspend",
            headers=tenant_headers(),
            json={"reason": "Test"},
        )
        
        # Now resume
        response = client.post(
            f"/api/subscriptions/{subscription.id}/resume",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "active"

    def test_cancel_subscription(self, client, tenant_headers, subscription):
        """Test POST /api/subscriptions/{id}/cancel."""
        client.post(
            f"/api/subscriptions/{subscription.id}/activate",
            headers=tenant_headers(),
        )
        
        response = client.post(
            f"/api/subscriptions/{subscription.id}/cancel",
            headers=tenant_headers(),
            json={"reason": "Test cancellation", "immediate": True},
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "cancelled"

    def test_generate_subscription_payment(self, client, tenant_headers, subscription):
        """Test POST /api/subscriptions/{id}/generate-payment."""
        client.post(
            f"/api/subscriptions/{subscription.id}/activate",
            headers=tenant_headers(),
        )
        
        response = client.post(
            f"/api/subscriptions/{subscription.id}/generate-payment",
            headers=tenant_headers(),
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert "payment_id" in data
        assert "amount" in data
