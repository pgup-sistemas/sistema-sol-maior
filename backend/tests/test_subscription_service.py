"""Unit tests for SubscriptionService."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from solmaior_backend.services.subscription_service import SubscriptionService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

# Import fixtures
pytest_plugins = ["tests.fixtures.financial_fixtures"]


class TestSubscriptionService:
    """Test cases for SubscriptionService."""

    def test_create_payment_plan(self, app, tenant_context, school):
        """Test creating a payment plan."""
        service = SubscriptionService()
        
        plan = service.create_payment_plan(
            name="Premium Plan",
            amount=Decimal("499.90"),
            billing_cycle="monthly",
            description="Premium monthly plan",
            setup_fee=Decimal("100.00"),
        )
        
        assert plan.id is not None
        assert plan.name == "Premium Plan"
        assert plan.amount == Decimal("499.90")
        assert plan.billing_cycle == "monthly"
        assert plan.school_id == school.id

    def test_create_payment_plan_invalid_amount(self, app, tenant_context):
        """Test creating payment plan with negative amount fails."""
        service = SubscriptionService()
        
        with pytest.raises(ValidationError, match="Amount must be non-negative"):
            service.create_payment_plan(
                name="Invalid Plan",
                amount=Decimal("-100.00"),
                billing_cycle="monthly",
            )

    def test_activate_subscription(self, app, tenant_context, subscription):
        """Test activating a subscription."""
        service = SubscriptionService()
        
        activated = service.activate_subscription(subscription.id)
        
        assert activated.status == "active"

    def test_suspend_and_resume_subscription(self, app, tenant_context, subscription):
        """Test suspending and resuming a subscription."""
        service = SubscriptionService()
        
        # Activate first
        service.activate_subscription(subscription.id)
        
        # Suspend
        suspended = service.suspend_subscription(subscription.id, reason="Test")
        assert suspended.status == "suspended"
        
        # Resume
        resumed = service.resume_subscription(subscription.id)
        assert resumed.status == "active"

    def test_cancel_subscription(self, app, tenant_context, subscription):
        """Test cancelling a subscription."""
        service = SubscriptionService()
        
        service.activate_subscription(subscription.id)
        
        cancelled = service.cancel_subscription(
            subscription.id,
            reason="Test cancellation",
            immediate=True,
        )
        
        assert cancelled.status == "cancelled"
        assert cancelled.cancelled_at is not None

    def test_generate_subscription_payment(self, app, tenant_context, subscription):
        """Test generating a payment for subscription."""
        service = SubscriptionService()
        
        service.activate_subscription(subscription.id)
        
        payment = service.generate_subscription_payment(subscription.id)
        
        assert payment.id is not None
        assert payment.subscription_id == subscription.id
        assert payment.amount == subscription.amount

    def test_calculate_next_billing_date_monthly(self, app, tenant_context):
        """Test monthly billing date calculation."""
        service = SubscriptionService()
        
        current = date(2025, 1, 15)
        next_date = service._calculate_next_billing_date(current, "monthly")
        
        assert next_date == date(2025, 2, 15)

    def test_calculate_next_billing_date_annual(self, app, tenant_context):
        """Test annual billing date calculation."""
        service = SubscriptionService()
        
        current = date(2025, 1, 15)
        next_date = service._calculate_next_billing_date(current, "annual")
        
        assert next_date == date(2026, 1, 15)
