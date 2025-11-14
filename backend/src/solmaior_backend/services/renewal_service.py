"""Service for managing enrollment renewals."""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, or_ as sa_or
from sqlalchemy.orm import Session

from solmaior_backend.db.models.core import (
    EnrollmentRenewal,
    Student,
    Course,
    Contract,
    Guardian,
    User,
    RenewalBatch,
    RenewalDiscountTier,
)
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError


class RenewalService(TenantService):
    """Service for enrollment renewal management."""

    def create_renewal(
        self,
        student_id: UUID,
        course_id: UUID,
        renewal_year: int,
        renewal_period: str,
        previous_contract_id: Optional[UUID] = None,
        new_monthly_amount: Optional[Decimal] = None,
        discount_offered: Decimal = Decimal("0.00"),
        early_bird_discount: bool = False,
        notes: Optional[str] = None,
        expiration_days: int = 60,
    ) -> EnrollmentRenewal:
        """Create a renewal invitation for a student."""
        school_id = self._current_school_id()
        student_id = self._normalize_uuid(student_id, "student_id")
        course_id = self._normalize_uuid(course_id, "course_id")
        
        # Validate student
        student = self.session.get(Student, student_id)
        if not student or student.school_id != school_id:
            raise NotFoundError(f"Student {student_id} not found")
        
        # Validate course
        course = self.session.get(Course, course_id)
        if not course or course.school_id != school_id:
            raise NotFoundError(f"Course {course_id} not found")
        
        # Validate previous contract if provided
        if previous_contract_id:
            previous_contract_id = self._normalize_uuid(previous_contract_id, "previous_contract_id")
            contract = self.session.get(Contract, previous_contract_id)
            if not contract or contract.school_id != school_id:
                raise NotFoundError(f"Contract {previous_contract_id} not found")
        
        # Set expiration
        expires_at = datetime.utcnow() + timedelta(days=expiration_days)
        
        renewal = EnrollmentRenewal(
            school_id=school_id,
            student_id=student_id,
            course_id=course_id,
            previous_contract_id=previous_contract_id,
            renewal_year=renewal_year,
            renewal_period=renewal_period,
            status="pending",
            new_monthly_amount=new_monthly_amount,
            discount_offered=discount_offered,
            early_bird_discount=early_bird_discount,
            expires_at=expires_at,
            notes=notes,
        )
        
        self.session.add(renewal)
        self.session.flush()
        return renewal

    def generate_batch_renewals(
        self,
        renewal_year: int,
        renewal_period: str,
        student_ids: Optional[list[UUID]] = None,
        course_ids: Optional[list[UUID]] = None,
        discount_offered: Decimal = Decimal("0.00"),
        early_bird_discount: bool = False,
        early_bird_deadline_days: int = 30,
        expiration_days: int = 60,
    ) -> list[EnrollmentRenewal]:
        """Generate renewal invitations in batch for multiple students."""
        school_id = self._current_school_id()
        
        # Build query for active students
        query = select(Student).where(
            Student.school_id == school_id,
            Student.status == "active",
        )
        
        if student_ids:
            query = query.where(Student.id.in_(student_ids))
        
        students = list(self.session.execute(query).scalars().all())
        
        renewals = []
        for student in students:
            # For each student, find their active courses
            # TODO: Query student's active contracts/enrollments
            
            # For now, create renewal with specified courses
            if course_ids:
                for course_id in course_ids:
                    try:
                        renewal = self.create_renewal(
                            student_id=student.id,
                            course_id=course_id,
                            renewal_year=renewal_year,
                            renewal_period=renewal_period,
                            discount_offered=discount_offered,
                            early_bird_discount=early_bird_discount,
                            expiration_days=expiration_days,
                        )
                        renewals.append(renewal)
                    except (ValidationError, NotFoundError):
                        continue
        
        return renewals

    def get_renewal(self, renewal_id: UUID) -> EnrollmentRenewal:
        """Get a renewal by ID."""
        school_id = self._current_school_id()
        renewal_id = self._normalize_uuid(renewal_id, "renewal_id")
        
        renewal = self.session.execute(
            select(EnrollmentRenewal).where(
                EnrollmentRenewal.id == renewal_id,
                EnrollmentRenewal.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not renewal:
            raise NotFoundError(f"Renewal {renewal_id} not found")
        
        return renewal

    def list_renewals(
        self,
        renewal_year: Optional[int] = None,
        status: Optional[str] = None,
        student_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EnrollmentRenewal], int]:
        """List renewals with pagination."""
        school_id = self._current_school_id()
        
        query = select(EnrollmentRenewal).where(EnrollmentRenewal.school_id == school_id)
        
        if renewal_year:
            query = query.where(EnrollmentRenewal.renewal_year == renewal_year)
        
        if status:
            query = query.where(EnrollmentRenewal.status == status)
        
        if student_id:
            student_id = self._normalize_uuid(student_id, "student_id")
            query = query.where(EnrollmentRenewal.student_id == student_id)
        
        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()
        
        # Get items
        query = query.order_by(EnrollmentRenewal.sent_at.desc()).limit(limit).offset(offset)
        renewals = list(self.session.execute(query).scalars().all())
        
        return renewals, total

    def confirm_renewal(
        self,
        renewal_id: UUID,
        confirmed_by_guardian_id: UUID,
        preferred_lesson_slot_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ) -> EnrollmentRenewal:
        """Confirm a renewal - called by guardian."""
        renewal = self.get_renewal(renewal_id)
        confirmed_by_guardian_id = self._normalize_uuid(confirmed_by_guardian_id, "confirmed_by_guardian_id")
        
        if renewal.status != "pending":
            raise ValidationError(f"Cannot confirm renewal with status {renewal.status}")
        
        # Validate guardian
        guardian = self.session.get(Guardian, confirmed_by_guardian_id)
        if not guardian or guardian.school_id != renewal.school_id:
            raise NotFoundError(f"Guardian {confirmed_by_guardian_id} not found")
        
        renewal.status = "confirmed"
        renewal.confirmed_at = datetime.utcnow()
        renewal.confirmed_by_guardian_id = confirmed_by_guardian_id
        
        if preferred_lesson_slot_id:
            renewal.reserved_lesson_slot_id = self._normalize_uuid(preferred_lesson_slot_id, "preferred_lesson_slot_id")
        
        if notes:
            renewal.notes = f"{renewal.notes}\n{notes}" if renewal.notes else notes
        
        self.session.flush()
        return renewal

    def decline_renewal(
        self,
        renewal_id: UUID,
        decline_reason: str,
    ) -> EnrollmentRenewal:
        """Decline a renewal."""
        renewal = self.get_renewal(renewal_id)
        
        if renewal.status != "pending":
            raise ValidationError(f"Cannot decline renewal with status {renewal.status}")
        
        renewal.status = "declined"
        renewal.declined_at = datetime.utcnow()
        renewal.decline_reason = decline_reason
        
        self.session.flush()
        return renewal

    def send_reminder(self, renewal_id: UUID) -> EnrollmentRenewal:
        """Send reminder for pending renewal."""
        renewal = self.get_renewal(renewal_id)
        
        if renewal.status != "pending":
            raise ValidationError(f"Cannot send reminder for renewal with status {renewal.status}")
        
        renewal.reminder_sent_at = datetime.utcnow()
        self.session.flush()
        return renewal

    def expire_old_renewals(self) -> list[EnrollmentRenewal]:
        """Expire pending renewals past expiration date."""
        school_id = self._current_school_id()
        now = datetime.utcnow()
        
        renewals = self.session.execute(
            select(EnrollmentRenewal).where(
                EnrollmentRenewal.school_id == school_id,
                EnrollmentRenewal.status == "pending",
                EnrollmentRenewal.expires_at <= now,
            )
        ).scalars().all()
        
        expired = []
        for renewal in renewals:
            renewal.status = "expired"
            expired.append(renewal)
        
        self.session.flush()
        return expired

    def get_renewal_stats(self, renewal_year: int) -> dict:
        """Get renewal statistics for a year."""
        school_id = self._current_school_id()
        
        renewals = self.session.execute(
            select(EnrollmentRenewal).where(
                EnrollmentRenewal.school_id == school_id,
                EnrollmentRenewal.renewal_year == renewal_year,
            )
        ).scalars().all()
        
        total = len(renewals)
        pending = sum(1 for r in renewals if r.status == "pending")
        confirmed = sum(1 for r in renewals if r.status == "confirmed")
        declined = sum(1 for r in renewals if r.status == "declined")
        expired = sum(1 for r in renewals if r.status == "expired")
        
        confirmation_rate = (confirmed / total * 100) if total > 0 else None
        decline_rate = (declined / total * 100) if total > 0 else None
        
        # Calculate average days to confirm
        confirmed_renewals = [r for r in renewals if r.status == "confirmed" and r.confirmed_at]
        if confirmed_renewals:
            days_to_confirm = [
                (r.confirmed_at - r.sent_at).days
                for r in confirmed_renewals
            ]
            avg_days = sum(days_to_confirm) / len(days_to_confirm)
        else:
            avg_days = None
        
        early_bird_count = sum(1 for r in renewals if r.early_bird_discount and r.status == "confirmed")
        
        # Calculate projected revenue
        confirmed_revenue = sum(
            r.new_monthly_amount * Decimal("12") if r.new_monthly_amount else Decimal("0")
            for r in renewals if r.status == "confirmed"
        )
        
        pending_revenue = sum(
            r.new_monthly_amount * Decimal("12") if r.new_monthly_amount else Decimal("0")
            for r in renewals if r.status == "pending"
        )
        
        stats = {
            "renewal_year": renewal_year,
            "total_sent": total,
            "pending_count": pending,
            "confirmed_count": confirmed,
            "declined_count": declined,
            "expired_count": expired,
            "confirmation_rate": confirmation_rate,
            "decline_rate": decline_rate,
            "average_days_to_confirm": avg_days,
            "early_bird_count": early_bird_count,
            "confirmed_revenue": confirmed_revenue,
            "pending_revenue": pending_revenue,
        }

        return stats

    # ===== BATCH MANAGEMENT =====

    def create_batch(
        self,
        name: str,
        renewal_year: int,
        renewal_period: str,
        deadline_date: date,
        base_discount_percentage: Decimal = Decimal("0.00"),
        early_bird_enabled: bool = False,
        reminder_days: int = 7,
        auto_send_reminders: bool = True,
        description: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> RenewalBatch:
        """Create a new renewal batch."""
        school_id = self._current_school_id()

        batch = RenewalBatch(
            school_id=school_id,
            name=name,
            description=description,
            renewal_year=renewal_year,
            renewal_period=renewal_period,
            status="draft",
            base_discount_percentage=base_discount_percentage,
            early_bird_enabled=early_bird_enabled,
            deadline_date=deadline_date,
            reminder_days=reminder_days,
            auto_send_reminders=auto_send_reminders,
            notes=notes,
        )

        self.session.add(batch)
        self.session.flush()
        return batch

    def get_batch(self, batch_id: UUID) -> RenewalBatch:
        """Get a batch by ID."""
        school_id = self._current_school_id()
        batch_id = self._normalize_uuid(batch_id, "batch_id")

        batch = self.session.execute(
            select(RenewalBatch).where(
                RenewalBatch.id == batch_id,
                RenewalBatch.school_id == school_id,
            )
        ).scalar_one_or_none()

        if not batch:
            raise NotFoundError(f"Batch {batch_id} not found")

        return batch

    def list_batches(
        self,
        status: Optional[str] = None,
        renewal_year: Optional[int] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[RenewalBatch], int]:
        """List batches with pagination."""
        school_id = self._current_school_id()

        query = select(RenewalBatch).where(RenewalBatch.school_id == school_id)

        if status:
            query = query.where(RenewalBatch.status == status)

        if renewal_year:
            query = query.where(RenewalBatch.renewal_year == renewal_year)

        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()

        # Get items
        query = query.order_by(RenewalBatch.created_at.desc()).limit(limit).offset(offset)
        batches = list(self.session.execute(query).scalars().all())

        return batches, total

    def update_batch_status(self, batch_id: UUID, status: str) -> RenewalBatch:
        """Update batch status."""
        batch = self.get_batch(batch_id)

        valid_statuses = ["draft", "scheduled", "processing", "sent", "completed", "cancelled", "paused"]
        if status not in valid_statuses:
            raise ValidationError(f"Invalid status: {status}")

        batch.status = status

        if status == "sent":
            batch.actual_send_date = datetime.utcnow()
        elif status in ["completed", "cancelled"]:
            batch.completed_at = datetime.utcnow()

        self.session.flush()
        return batch

    def process_batch(
        self,
        batch_id: UUID,
        student_ids: Optional[list[UUID]] = None,
        course_ids: Optional[list[UUID]] = None,
    ) -> dict:
        """Process a batch to create renewal invitations."""
        batch = self.get_batch(batch_id)

        if batch.status not in ["draft", "scheduled"]:
            raise ValidationError(f"Cannot process batch with status: {batch.status}")

        # Update batch status
        batch.status = "processing"
        batch.actual_send_date = datetime.utcnow()
        self.session.flush()

        try:
            # Get active discount tiers for this batch
            discount_tiers = self.get_active_discount_tiers()

            # Create renewals
            renewals = self._create_batch_renewals(
                batch=batch,
                student_ids=student_ids,
                course_ids=course_ids,
                discount_tiers=discount_tiers,
            )

            # Update batch statistics
            batch.processed_students = len(set(r.student_id for r in renewals))
            batch.successful_invitations = len(renewals)
            batch.failed_invitations = 0  # TODO: Handle failures
            batch.status = "sent"
            batch.completed_at = datetime.utcnow()

            self.session.flush()

            return {
                "batch_id": batch.id,
                "processed_students": batch.processed_students,
                "successful_invitations": batch.successful_invitations,
                "failed_invitations": batch.failed_invitations,
            }

        except Exception as e:
            batch.status = "draft"  # Reset on failure
            self.session.flush()
            raise e

    def _create_batch_renewals(
        self,
        batch: RenewalBatch,
        student_ids: Optional[list[UUID]] = None,
        course_ids: Optional[list[UUID]] = None,
        discount_tiers: Optional[list[RenewalDiscountTier]] = None,
    ) -> list[EnrollmentRenewal]:
        """Create renewal invitations for a batch."""
        school_id = self._current_school_id()

        # Build query for active students
        query = select(Student).where(
            Student.school_id == school_id,
            Student.status == "active",
        )

        if student_ids:
            query = query.where(Student.id.in_(student_ids))

        students = list(self.session.execute(query).scalars().all())

        renewals = []
        for student in students:
            # For each student, find their active courses
            # TODO: Query student's active contracts/enrollments

            # For now, create renewal with specified courses or all courses
            target_course_ids = course_ids or []  # TODO: Get from student's active enrollments

            for course_id in target_course_ids:
                try:
                    # Determine discount tier
                    discount_tier = self._determine_discount_tier(
                        batch.deadline_date,
                        discount_tiers or []
                    )

                    renewal = self.create_renewal(
                        student_id=student.id,
                        course_id=course_id,
                        renewal_year=batch.renewal_year,
                        renewal_period=batch.renewal_period,
                        discount_offered=batch.base_discount_percentage,
                        early_bird_discount=batch.early_bird_enabled,
                        expiration_days=(batch.deadline_date - date.today()).days,
                    )

                    # Associate with batch and discount tier
                    renewal.batch_id = batch.id
                    renewal.discount_tier_id = discount_tier.id if discount_tier else None
                    renewal.applied_discount_percentage = discount_tier.discount_percentage if discount_tier else batch.base_discount_percentage

                    # Calculate final amount
                    if renewal.new_monthly_amount:
                        discount_amount = renewal.new_monthly_amount * (renewal.applied_discount_percentage / Decimal("100"))
                        renewal.final_amount = renewal.new_monthly_amount - discount_amount

                    renewals.append(renewal)

                except (ValidationError, NotFoundError):
                    continue

        return renewals

    def _determine_discount_tier(
        self,
        deadline_date: date,
        discount_tiers: list[RenewalDiscountTier]
    ) -> Optional[RenewalDiscountTier]:
        """Determine which discount tier applies based on current date."""
        now = date.today()
        days_until_deadline = (deadline_date - now).days

        # Find the best (highest priority) applicable tier
        applicable_tiers = [
            tier for tier in discount_tiers
            if days_until_deadline >= tier.days_before_deadline
        ]

        if not applicable_tiers:
            return None

        # Return the tier with highest priority (lowest priority number)
        return min(applicable_tiers, key=lambda t: t.priority)

    # ===== DISCOUNT TIER MANAGEMENT =====

    def create_discount_tier(
        self,
        name: str,
        discount_percentage: Decimal,
        days_before_deadline: int,
        description: Optional[str] = None,
        priority: int = 0,
    ) -> RenewalDiscountTier:
        """Create a discount tier."""
        school_id = self._current_school_id()

        if discount_percentage < 0 or discount_percentage > 100:
            raise ValidationError("Discount percentage must be between 0 and 100")

        if days_before_deadline < 0:
            raise ValidationError("Days before deadline must be non-negative")

        tier = RenewalDiscountTier(
            school_id=school_id,
            name=name,
            description=description,
            discount_percentage=discount_percentage,
            days_before_deadline=days_before_deadline,
            priority=priority,
            is_active=True,
        )

        self.session.add(tier)
        self.session.flush()
        return tier

    def get_active_discount_tiers(self) -> list[RenewalDiscountTier]:
        """Get all active discount tiers ordered by priority."""
        school_id = self._current_school_id()

        tiers = self.session.execute(
            select(RenewalDiscountTier).where(
                RenewalDiscountTier.school_id == school_id,
                RenewalDiscountTier.is_active == True,
            ).order_by(RenewalDiscountTier.priority)
        ).scalars().all()

        return list(tiers)

    def update_discount_tier(
        self,
        tier_id: UUID,
        **updates
    ) -> RenewalDiscountTier:
        """Update a discount tier."""
        school_id = self._current_school_id()
        tier_id = self._normalize_uuid(tier_id, "tier_id")

        tier = self.session.execute(
            select(RenewalDiscountTier).where(
                RenewalDiscountTier.id == tier_id,
                RenewalDiscountTier.school_id == school_id,
            )
        ).scalar_one_or_none()

        if not tier:
            raise NotFoundError(f"Discount tier {tier_id} not found")

        for key, value in updates.items():
            if hasattr(tier, key):
                setattr(tier, key, value)

        self.session.flush()
        return tier

    # ===== AUTOMATED DEADLINE MANAGEMENT =====

    def process_expired_renewals(self) -> list[EnrollmentRenewal]:
        """Process expired renewals and send automated reminders."""
        school_id = self._current_school_id()
        now = datetime.utcnow()

        # Find expired renewals
        expired = self.session.execute(
            select(EnrollmentRenewal).where(
                EnrollmentRenewal.school_id == school_id,
                EnrollmentRenewal.status == "pending",
                EnrollmentRenewal.expires_at <= now,
            )
        ).scalars().all()

        # Mark as expired
        for renewal in expired:
            renewal.status = "expired"

        self.session.flush()
        return list(expired)

    def send_automated_reminders(self) -> dict:
        """Send automated reminders for renewals approaching deadline."""
        school_id = self._current_school_id()
        now = datetime.utcnow()

        # Get batches with auto reminders enabled
        batches = self.session.execute(
            select(RenewalBatch).where(
                RenewalBatch.school_id == school_id,
                RenewalBatch.status == "sent",
                RenewalBatch.auto_send_reminders == True,
            )
        ).scalars().all()

        reminders_sent = 0
        errors = 0

        for batch in batches:
            try:
                days_until_deadline = (batch.deadline_date - date.today()).days

                if days_until_deadline <= batch.reminder_days:
                    # Find renewals that haven't been reminded recently
                    renewals_to_remind = self.session.execute(
                        select(EnrollmentRenewal).where(
                            EnrollmentRenewal.batch_id == batch.id,
                            EnrollmentRenewal.status == "pending",
                            EnrollmentRenewal.reminder_count < 3,  # Max 3 reminders
                            # Either never reminded or last reminder was more than 3 days ago
                            sa_or(
                                EnrollmentRenewal.last_reminder_sent_at.is_(None),
                                EnrollmentRenewal.last_reminder_sent_at <= (now - timedelta(days=3))
                            )
                        )
                    ).scalars().all()

                    for renewal in renewals_to_remind:
                        try:
                            self.send_reminder(renewal.id)
                            reminders_sent += 1
                        except Exception:
                            errors += 1

            except Exception:
                errors += 1
                continue

        return {
            "reminders_sent": reminders_sent,
            "errors": errors,
        }

    # ===== BATCH ANALYTICS =====

    def get_batch_analytics(self, batch_id: UUID) -> dict:
        """Get detailed analytics for a batch."""
        batch = self.get_batch(batch_id)

        # Get all renewals for this batch
        renewals = self.session.execute(
            select(EnrollmentRenewal).where(EnrollmentRenewal.batch_id == batch_id)
        ).scalars().all()

        # Calculate metrics
        total_renewals = len(renewals)
        pending = sum(1 for r in renewals if r.status == "pending")
        confirmed = sum(1 for r in renewals if r.status == "confirmed")
        declined = sum(1 for r in renewals if r.status == "declined")
        expired = sum(1 for r in renewals if r.status == "expired")

        # Response rate
        response_rate = (confirmed + declined) / total_renewals * 100 if total_renewals > 0 else 0

        # Confirmation rate
        confirmation_rate = confirmed / (confirmed + declined) * 100 if (confirmed + declined) > 0 else 0

        # Revenue projections
        confirmed_revenue = sum(
            r.final_amount or r.new_monthly_amount or 0
            for r in renewals if r.status == "confirmed"
        )
        pending_revenue = sum(
            r.final_amount or r.new_monthly_amount or 0
            for r in renewals if r.status == "pending"
        )

        # Average discount applied
        discounts_applied = [
            r.applied_discount_percentage for r in renewals
            if r.applied_discount_percentage and r.applied_discount_percentage > 0
        ]
        avg_discount = sum(discounts_applied) / len(discounts_applied) if discounts_applied else 0

        # Days to response analysis
        response_times = []
        for renewal in renewals:
            if renewal.status in ["confirmed", "declined"] and renewal.sent_at:
                if renewal.status == "confirmed" and renewal.confirmed_at:
                    days = (renewal.confirmed_at - renewal.sent_at).days
                elif renewal.status == "declined" and renewal.declined_at:
                    days = (renewal.declined_at - renewal.sent_at).days
                else:
                    continue
                response_times.append(days)

        avg_response_time = sum(response_times) / len(response_times) if response_times else None

        # Reminder effectiveness
        reminded_renewals = [r for r in renewals if r.reminder_count and r.reminder_count > 0]
        reminded_responses = sum(1 for r in reminded_renewals if r.status in ["confirmed", "declined"])
        reminder_conversion_rate = reminded_responses / len(reminded_renewals) * 100 if reminded_renewals else 0

        return {
            "batch_id": str(batch.id),
            "batch_name": batch.name,
            "renewal_year": batch.renewal_year,
            "deadline_date": batch.deadline_date.isoformat() if batch.deadline_date else None,
            "status": batch.status,
            "total_renewals": total_renewals,
            "pending_count": pending,
            "confirmed_count": confirmed,
            "declined_count": declined,
            "expired_count": expired,
            "response_rate": round(response_rate, 2),
            "confirmation_rate": round(confirmation_rate, 2),
            "confirmed_revenue": float(confirmed_revenue),
            "pending_revenue": float(pending_revenue),
            "average_discount": round(avg_discount, 2),
            "average_response_time_days": avg_response_time,
            "reminder_conversion_rate": round(reminder_conversion_rate, 2),
            "total_reminders_sent": sum(r.reminder_count or 0 for r in renewals),
        }

    def get_batches_summary(self) -> dict:
        """Get summary analytics for all batches."""
        school_id = self._current_school_id()

        batches = self.session.execute(
            select(RenewalBatch).where(RenewalBatch.school_id == school_id)
        ).scalars().all()

        total_batches = len(batches)
        active_batches = sum(1 for b in batches if b.status in ["scheduled", "processing", "sent"])
        completed_batches = sum(1 for b in batches if b.status == "completed")

        # Aggregate metrics
        total_renewals_sent = sum(b.successful_invitations for b in batches)
        total_responses = 0
        total_confirmations = 0

        for batch in batches:
            renewals = self.session.execute(
                select(EnrollmentRenewal).where(EnrollmentRenewal.batch_id == batch.id)
            ).scalars().all()

            for renewal in renewals:
                if renewal.status in ["confirmed", "declined"]:
                    total_responses += 1
                if renewal.status == "confirmed":
                    total_confirmations += 1

        response_rate = total_responses / total_renewals_sent * 100 if total_renewals_sent > 0 else 0
        confirmation_rate = total_confirmations / total_responses * 100 if total_responses > 0 else 0

        return {
            "total_batches": total_batches,
            "active_batches": active_batches,
            "completed_batches": completed_batches,
            "total_renewals_sent": total_renewals_sent,
            "overall_response_rate": round(response_rate, 2),
            "overall_confirmation_rate": round(confirmation_rate, 2),
        }

    # ===== BULK OPERATIONS =====

    def bulk_update_batch_status(self, batch_ids: list[UUID], status: str) -> dict:
        """Update status for multiple batches."""
        valid_statuses = ["draft", "scheduled", "processing", "sent", "completed", "cancelled", "paused"]

        if status not in valid_statuses:
            raise ValidationError(f"Invalid status: {status}")

        updated = 0
        errors = 0

        for batch_id in batch_ids:
            try:
                self.update_batch_status(batch_id, status)
                updated += 1
            except Exception:
                errors += 1

        return {
            "updated": updated,
            "errors": errors,
            "total": len(batch_ids),
        }

    def bulk_delete_batches(self, batch_ids: list[UUID]) -> dict:
        """Delete multiple batches (only draft batches can be deleted)."""
        deleted = 0
        errors = 0

        for batch_id in batch_ids:
            try:
                batch = self.get_batch(batch_id)
                if batch.status != "draft":
                    raise ValidationError(f"Cannot delete batch with status: {batch.status}")

                # Delete associated renewals first
                self.session.execute(
                    select(EnrollmentRenewal).where(EnrollmentRenewal.batch_id == batch_id)
                ).delete()

                # Delete batch
                self.session.delete(batch)
                self.session.commit()
                deleted += 1

            except Exception:
                errors += 1
                self.session.rollback()

        return {
            "deleted": deleted,
            "errors": errors,
            "total": len(batch_ids),
        }
