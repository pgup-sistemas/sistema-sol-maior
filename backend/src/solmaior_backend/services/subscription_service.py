"""Service for managing subscriptions and payment plans."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from solmaior_backend.db.models.core import (
    PaymentPlan,
    Subscription,
    Payment,
    Student,
    Contract,
)
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError


class SubscriptionService(TenantService):
    """Service for subscription management."""

    # ===== PAYMENT PLAN METHODS =====

    def create_payment_plan(
        self,
        name: str,
        amount: Decimal,
        billing_cycle: str = "monthly",
        description: Optional[str] = None,
        setup_fee: Decimal = Decimal("0.00"),
        is_active: bool = True,
    ) -> PaymentPlan:
        """Create a new payment plan."""
        school_id = self._current_school_id()
        
        if amount < 0:
            raise ValidationError("Amount must be non-negative")
        
        if billing_cycle not in ["monthly", "quarterly", "semiannual", "annual"]:
            raise ValidationError("Invalid billing cycle")

        plan = PaymentPlan(
            school_id=school_id,
            name=name,
            description=description,
            billing_cycle=billing_cycle,
            amount=amount,
            setup_fee=setup_fee,
            is_active=is_active,
        )
        
        self.session.add(plan)
        self.session.flush()
        return plan

    def get_payment_plan(self, plan_id: UUID) -> PaymentPlan:
        """Get a payment plan by ID."""
        school_id = self._current_school_id()
        plan_id = self._normalize_uuid(plan_id, "plan_id")
        
        plan = self.session.execute(
            select(PaymentPlan).where(
                PaymentPlan.id == plan_id,
                PaymentPlan.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not plan:
            raise NotFoundError(f"Payment plan {plan_id} not found")
        
        return plan

    def list_payment_plans(
        self,
        is_active: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[PaymentPlan], int]:
        """List payment plans with pagination."""
        school_id = self._current_school_id()
        
        query = select(PaymentPlan).where(PaymentPlan.school_id == school_id)
        
        if is_active is not None:
            query = query.where(PaymentPlan.is_active == is_active)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()
        
        # Get items
        query = query.order_by(PaymentPlan.created_at.desc()).limit(limit).offset(offset)
        plans = list(self.session.execute(query).scalars().all())
        
        return plans, total

    def update_payment_plan(
        self,
        plan_id: UUID,
        **updates,
    ) -> PaymentPlan:
        """Update a payment plan."""
        plan = self.get_payment_plan(plan_id)
        
        allowed_fields = {"name", "description", "billing_cycle", "amount", "setup_fee", "is_active"}
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(plan, field, value)
        
        self.session.flush()
        return plan

    # ===== SUBSCRIPTION METHODS =====

    def create_subscription(
        self,
        student_id: UUID,
        contract_id: UUID,
        plan_id: UUID,
        amount: Decimal,
        start_date: date,
        billing_cycle: str = "monthly",
        trial_end_date: Optional[date] = None,
        auto_renew: bool = True,
    ) -> Subscription:
        """Create a new subscription."""
        school_id = self._current_school_id()
        student_id = self._normalize_uuid(student_id, "student_id")
        contract_id = self._normalize_uuid(contract_id, "contract_id")
        plan_id = self._normalize_uuid(plan_id, "plan_id")
        
        # Validate student exists
        student = self.session.get(Student, student_id)
        if not student or student.school_id != school_id:
            raise NotFoundError(f"Student {student_id} not found")
        
        # Validate contract exists
        contract = self.session.get(Contract, contract_id)
        if not contract or contract.school_id != school_id:
            raise NotFoundError(f"Contract {contract_id} not found")
        
        # Validate plan exists
        plan = self.get_payment_plan(plan_id)
        
        if amount < 0:
            raise ValidationError("Amount must be non-negative")
        
        # Calculate next billing date
        next_billing_date = self._calculate_next_billing_date(start_date, billing_cycle)
        
        subscription = Subscription(
            school_id=school_id,
            student_id=student_id,
            contract_id=contract_id,
            plan_id=plan_id,
            status="pending",
            billing_cycle=billing_cycle,
            amount=amount,
            start_date=start_date,
            next_billing_date=next_billing_date,
            trial_end_date=trial_end_date,
            auto_renew=auto_renew,
        )
        
        self.session.add(subscription)
        self.session.flush()
        return subscription

    def get_subscription(self, subscription_id: UUID) -> Subscription:
        """Get a subscription by ID."""
        school_id = self._current_school_id()
        subscription_id = self._normalize_uuid(subscription_id, "subscription_id")
        
        subscription = self.session.execute(
            select(Subscription).where(
                Subscription.id == subscription_id,
                Subscription.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not subscription:
            raise NotFoundError(f"Subscription {subscription_id} not found")
        
        return subscription

    def list_subscriptions(
        self,
        student_id: Optional[UUID] = None,
        status: Optional[str] = None,
        student_name: Optional[str] = None,
        plan_type: Optional[str] = None,
        start_date_from: Optional[date] = None,
        start_date_to: Optional[date] = None,
        next_billing_from: Optional[date] = None,
        next_billing_to: Optional[date] = None,
        amount_min: Optional[Decimal] = None,
        amount_max: Optional[Decimal] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Subscription], int]:
        """List subscriptions with advanced filters and pagination."""
        school_id = self._current_school_id()

        # Build query with joins for filtering
        query = select(Subscription).where(Subscription.school_id == school_id)

        # Join with Student for name filtering
        if student_name:
            query = query.join(Student, Subscription.student_id == Student.id)

        # Join with PaymentPlan for plan type filtering
        if plan_type:
            query = query.join(PaymentPlan, Subscription.plan_id == PaymentPlan.id)

        # Apply filters
        if student_id:
            student_id = self._normalize_uuid(student_id, "student_id")
            query = query.where(Subscription.student_id == student_id)

        if status:
            query = query.where(Subscription.status == status)

        if student_name:
            query = query.where(Student.name.ilike(f"%{student_name}%"))

        if plan_type:
            query = query.where(PaymentPlan.billing_cycle == plan_type)

        if start_date_from:
            query = query.where(Subscription.start_date >= start_date_from)

        if start_date_to:
            query = query.where(Subscription.start_date <= start_date_to)

        if next_billing_from:
            query = query.where(Subscription.next_billing_date >= next_billing_from)

        if next_billing_to:
            query = query.where(Subscription.next_billing_date <= next_billing_to)

        if amount_min is not None:
            query = query.where(Subscription.amount >= amount_min)

        if amount_max is not None:
            query = query.where(Subscription.amount <= amount_max)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()

        # Get items
        query = query.order_by(Subscription.created_at.desc()).limit(limit).offset(offset)

        subscriptions = list(self.session.execute(query).scalars().all())

        return subscriptions, total

    def update_subscription(
        self,
        subscription_id: UUID,
        **updates,
    ) -> Subscription:
        """Update a subscription."""
        subscription = self.get_subscription(subscription_id)
        
        allowed_fields = {
            "plan_id", "billing_cycle", "amount", "next_billing_date",
            "trial_end_date", "auto_renew"
        }
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(subscription, field, value)
        
        self.session.flush()
        return subscription

    def activate_subscription(self, subscription_id: UUID) -> Subscription:
        """Activate a pending subscription."""
        subscription = self.get_subscription(subscription_id)
        
        if subscription.status != "pending":
            raise ValidationError(f"Cannot activate subscription with status {subscription.status}")
        
        subscription.status = "active"
        self.session.flush()
        return subscription

    def suspend_subscription(
        self,
        subscription_id: UUID,
        reason: str,
    ) -> Subscription:
        """Suspend an active subscription."""
        subscription = self.get_subscription(subscription_id)
        
        if subscription.status not in ["active", "pending"]:
            raise ValidationError(f"Cannot suspend subscription with status {subscription.status}")
        
        subscription.status = "suspended"
        subscription.cancellation_reason = reason  # Reusing field for suspension reason
        self.session.flush()
        return subscription

    def resume_subscription(self, subscription_id: UUID) -> Subscription:
        """Resume a suspended subscription."""
        subscription = self.get_subscription(subscription_id)
        
        if subscription.status != "suspended":
            raise ValidationError("Can only resume suspended subscriptions")
        
        subscription.status = "active"
        subscription.cancellation_reason = None
        self.session.flush()
        return subscription

    def cancel_subscription(
        self,
        subscription_id: UUID,
        reason: str,
        immediate: bool = False,
    ) -> Subscription:
        """Cancel a subscription."""
        subscription = self.get_subscription(subscription_id)
        
        if subscription.status == "cancelled":
            raise ValidationError("Subscription is already cancelled")
        
        subscription.status = "cancelled"
        subscription.cancelled_at = datetime.utcnow()
        subscription.cancellation_reason = reason
        
        if not immediate:
            # Keep subscription active until next billing date
            subscription.auto_renew = False
        
        self.session.flush()
        return subscription

    def generate_subscription_payment(self, subscription_id: UUID) -> Payment:
        """Generate a payment for a subscription billing cycle."""
        subscription = self.get_subscription(subscription_id)
        
        if subscription.status not in ["active", "pending"]:
            raise ValidationError(f"Cannot generate payment for subscription with status {subscription.status}")
        
        # Check if in trial period
        if subscription.trial_end_date and date.today() < subscription.trial_end_date:
            raise ValidationError("Subscription is in trial period")
        
        # Create payment
        payment = Payment(
            school_id=subscription.school_id,
            subscription_id=subscription.id,
            student_id=subscription.student_id,
            amount=subscription.amount,
            due_date=subscription.next_billing_date,
            payment_method="boleto",  # Default
            status="pending",
            description=f"Subscription payment - {subscription.billing_cycle}",
        )
        
        self.session.add(payment)
        
        # Update subscription
        subscription.last_billing_date = subscription.next_billing_date
        subscription.next_billing_date = self._calculate_next_billing_date(
            subscription.next_billing_date,
            subscription.billing_cycle
        )
        
        self.session.flush()
        return payment

    def get_subscription_payments(self, subscription_id: UUID) -> list[Payment]:
        """Get all payments for a subscription."""
        school_id = self._current_school_id()
        subscription_id = self._normalize_uuid(subscription_id, "subscription_id")

        # Verify subscription exists and belongs to school
        subscription = self.session.get(Subscription, subscription_id)
        if not subscription or subscription.school_id != school_id:
            raise NotFoundError(f"Subscription {subscription_id} not found")

        # Get payments ordered by due date descending
        payments = self.session.execute(
            select(Payment).where(
                Payment.subscription_id == subscription_id,
                Payment.school_id == school_id
            ).order_by(Payment.due_date.desc())
        ).scalars().all()

        return list(payments)

    def bulk_activate_subscriptions(self, subscription_ids: list[UUID]) -> dict[str, list]:
        """Bulk activate multiple subscriptions."""
        school_id = self._current_school_id()
        successful = []
        failed = []

        for subscription_id in subscription_ids:
            try:
                subscription_id = self._normalize_uuid(subscription_id, "subscription_id")
                subscription = self.activate_subscription(subscription_id)
                successful.append(str(subscription.id))
            except (ValidationError, NotFoundError) as e:
                failed.append({"id": str(subscription_id), "error": str(e)})

        return {"successful": successful, "failed": failed}

    def bulk_suspend_subscriptions(self, subscription_ids: list[UUID], reason: str) -> dict[str, list]:
        """Bulk suspend multiple subscriptions."""
        school_id = self._current_school_id()
        successful = []
        failed = []

        for subscription_id in subscription_ids:
            try:
                subscription_id = self._normalize_uuid(subscription_id, "subscription_id")
                subscription = self.suspend_subscription(subscription_id, reason)
                successful.append(str(subscription.id))
            except (ValidationError, NotFoundError) as e:
                failed.append({"id": str(subscription_id), "error": str(e)})

        return {"successful": successful, "failed": failed}

    def bulk_cancel_subscriptions(self, subscription_ids: list[UUID], reason: str, immediate: bool = False) -> dict[str, list]:
        """Bulk cancel multiple subscriptions."""
        school_id = self._current_school_id()
        successful = []
        failed = []

        for subscription_id in subscription_ids:
            try:
                subscription_id = self._normalize_uuid(subscription_id, "subscription_id")
                subscription = self.cancel_subscription(subscription_id, reason, immediate)
                successful.append(str(subscription.id))
            except (ValidationError, NotFoundError) as e:
                failed.append({"id": str(subscription_id), "error": str(e)})

        return {"successful": successful, "failed": failed}

    def bulk_generate_payments(self, subscription_ids: list[UUID]) -> dict[str, list]:
        """Bulk generate payments for multiple subscriptions."""
        school_id = self._current_school_id()
        successful = []
        failed = []

        for subscription_id in subscription_ids:
            try:
                subscription_id = self._normalize_uuid(subscription_id, "subscription_id")
                payment = self.generate_subscription_payment(subscription_id)
                successful.append({
                    "subscription_id": str(subscription_id),
                    "payment_id": str(payment.id),
                    "amount": str(payment.amount),
                    "due_date": payment.due_date.isoformat()
                })
            except (ValidationError, NotFoundError) as e:
                failed.append({"id": str(subscription_id), "error": str(e)})

        return {"successful": successful, "failed": failed}

    def get_subscription_payment_stats(self, subscription_id: UUID) -> dict:
        """Get payment statistics for a subscription."""
        school_id = self._current_school_id()
        subscription_id = self._normalize_uuid(subscription_id, "subscription_id")

        # Verify subscription exists
        subscription = self.session.get(Subscription, subscription_id)
        if not subscription or subscription.school_id != school_id:
            raise NotFoundError(f"Subscription {subscription_id} not found")

        # Get payment statistics
        payments = self.session.execute(
            select(
                func.count(Payment.id).label('total_payments'),
                func.sum(Payment.amount).label('total_amount'),
                func.sum(Payment.total_paid).label('total_paid'),
                func.count(Payment.id).filter(Payment.status == 'paid').label('paid_count'),
                func.count(Payment.id).filter(Payment.status == 'overdue').label('overdue_count'),
                func.count(Payment.id).filter(Payment.status == 'pending').label('pending_count'),
            ).where(
                Payment.subscription_id == subscription_id,
                Payment.school_id == school_id
            )
        ).first()

        return {
            "total_payments": payments.total_payments or 0,
            "total_amount": float(payments.total_amount or 0),
            "total_paid": float(payments.total_paid or 0),
            "paid_count": payments.paid_count or 0,
            "overdue_count": payments.overdue_count or 0,
            "pending_count": payments.pending_count or 0,
        }

    def process_due_subscriptions(self, target_date: Optional[date] = None) -> list[Payment]:
        """Process all subscriptions due for billing."""
        school_id = self._current_school_id()
        target_date = target_date or date.today()

        # Find subscriptions due for billing
        subscriptions = self.session.execute(
            select(Subscription).where(
                Subscription.school_id == school_id,
                Subscription.status == "active",
                Subscription.next_billing_date <= target_date,
                Subscription.auto_renew == True,
            )
        ).scalars().all()

        payments = []
        for subscription in subscriptions:
            try:
                payment = self.generate_subscription_payment(subscription.id)
                payments.append(payment)
            except (ValidationError, NotFoundError) as e:
                # Log error but continue processing
                print(f"Error processing subscription {subscription.id}: {e}")
                continue

        return payments

    # ===== HELPER METHODS =====

    def _calculate_next_billing_date(self, current_date: date, billing_cycle: str) -> date:
        """Calculate the next billing date based on cycle."""
        if billing_cycle == "monthly":
            # Add 1 month
            if current_date.month == 12:
                return date(current_date.year + 1, 1, current_date.day)
            else:
                try:
                    return date(current_date.year, current_date.month + 1, current_date.day)
                except ValueError:
                    # Handle month-end edge cases (e.g., Jan 31 -> Feb 28)
                    next_month = current_date.month + 1
                    return date(current_date.year, next_month, 1) + timedelta(days=-1)
        
        elif billing_cycle == "quarterly":
            # Add 3 months
            return current_date + timedelta(days=90)
        
        elif billing_cycle == "semiannual":
            # Add 6 months
            return current_date + timedelta(days=180)
        
        elif billing_cycle == "annual":
            # Add 1 year
            return date(current_date.year + 1, current_date.month, current_date.day)
        
        else:
            raise ValidationError(f"Invalid billing cycle: {billing_cycle}")
