"""Service for managing waitlist entries (assisted waitlist)."""

from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import Session

from solmaior_backend.db.models.core import (
    WaitlistEntry,
    Student,
    Course,
    Teacher,
    Lesson,
    User,
    StudentGuardian,
    Guardian,
)
from sqlalchemy.orm import joinedload
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError


class WaitlistService(TenantService):
    """Service for waitlist management - ASSISTED, not automatic."""

    def add_to_waitlist(
        self,
        student_id: UUID,
        course_id: UUID,
        preferred_teacher_id: Optional[UUID] = None,
        preferred_day: Optional[int] = None,
        preferred_time: Optional[time] = None,
        preferred_duration: Optional[int] = None,
        priority_override: Optional[int] = None,
        notes: Optional[str] = None,
    ) -> WaitlistEntry:
        """Add a student to the waitlist for a course."""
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
        
        # Validate teacher if provided
        if preferred_teacher_id:
            preferred_teacher_id = self._normalize_uuid(preferred_teacher_id, "preferred_teacher_id")
            teacher = self.session.get(Teacher, preferred_teacher_id)
            if not teacher or teacher.school_id != school_id:
                raise NotFoundError(f"Teacher {preferred_teacher_id} not found")
        
        # Validate preferred_day
        if preferred_day is not None and (preferred_day < 0 or preferred_day > 6):
            raise ValidationError("Preferred day must be between 0 (Monday) and 6 (Sunday)")
        
        # Validate preferred_duration
        if preferred_duration is not None and preferred_duration not in [30, 45, 60]:
            raise ValidationError("Preferred duration must be 30, 45, or 60 minutes")
        
        # Check if student already on waitlist for this course
        existing = self.session.execute(
            select(WaitlistEntry).where(
                WaitlistEntry.school_id == school_id,
                WaitlistEntry.student_id == student_id,
                WaitlistEntry.course_id == course_id,
                WaitlistEntry.status.in_(["waiting", "available", "notified"]),
            )
        ).scalar_one_or_none()
        
        if existing:
            raise ValidationError("Student is already on waitlist for this course")
        
        # Set expiration (90 days from now as per SPEC)
        expires_at = datetime.utcnow() + timedelta(days=90)

        entry = WaitlistEntry(
            school_id=school_id,
            student_id=student_id,
            course_id=course_id,
            preferred_teacher_id=preferred_teacher_id,
            preferred_day=preferred_day,
            preferred_time=preferred_time,
            preferred_duration=preferred_duration,
            status="waiting",
            priority=priority_override if priority_override is not None else 0,  # Initial priority, will be updated
            expires_at=expires_at,
            notes=notes,
        )

        self.session.add(entry)
        self.session.flush()

        # Calculate dynamic priority after creation
        if priority_override is None:
            entry.priority = self.calculate_dynamic_priority(entry)
            self.session.flush()

        return entry

    def get_waitlist_entry(self, entry_id: UUID) -> WaitlistEntry:
        """Get a waitlist entry by ID."""
        school_id = self._current_school_id()
        entry_id = self._normalize_uuid(entry_id, "entry_id")
        
        entry = self.session.execute(
            select(WaitlistEntry).where(
                WaitlistEntry.id == entry_id,
                WaitlistEntry.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not entry:
            raise NotFoundError(f"Waitlist entry {entry_id} not found")
        
        return entry

    def list_waitlist_entries(
        self,
        course_id: Optional[UUID] = None,
        status: Optional[str] = None,
        student_id: Optional[UUID] = None,
        order_by_priority: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[WaitlistEntry], int]:
        """List waitlist entries with pagination."""
        school_id = self._current_school_id()

        query = select(WaitlistEntry).options(
            joinedload(WaitlistEntry.student),
            joinedload(WaitlistEntry.course),
            joinedload(WaitlistEntry.preferred_teacher),
        ).where(WaitlistEntry.school_id == school_id)

        if course_id:
            course_id = self._normalize_uuid(course_id, "course_id")
            query = query.where(WaitlistEntry.course_id == course_id)

        if status:
            query = query.where(WaitlistEntry.status == status)

        if student_id:
            student_id = self._normalize_uuid(student_id, "student_id")
            query = query.where(WaitlistEntry.student_id == student_id)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()

        # Order
        if order_by_priority:
            query = query.order_by(
                WaitlistEntry.priority.desc(),
                WaitlistEntry.requested_at.asc()
            )
        else:
            query = query.order_by(WaitlistEntry.requested_at.asc())

        # Paginate
        query = query.limit(limit).offset(offset)
        entries = list(self.session.execute(query).scalars().all())

        return entries, total

    def update_waitlist_entry(
        self,
        entry_id: UUID,
        **updates,
    ) -> WaitlistEntry:
        """Update a waitlist entry."""
        entry = self.get_waitlist_entry(entry_id)
        
        allowed_fields = {
            "preferred_teacher_id", "preferred_day", "preferred_time",
            "preferred_duration", "priority", "notes"
        }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(entry, field, value)
        
        self.session.flush()
        return entry

    def mark_as_available(
        self,
        entry_id: UUID,
        available_slot_id: UUID,
        notes: Optional[str] = None,
    ) -> WaitlistEntry:
        """
        Mark a waitlist entry as available when a matching slot opens.
        SPEC: System flags entries as 'available' - secretary makes final decision.
        """
        entry = self.get_waitlist_entry(entry_id)
        available_slot_id = self._normalize_uuid(available_slot_id, "available_slot_id")

        if entry.status not in ["waiting"]:
            raise ValidationError(f"Cannot mark entry with status {entry.status} as available")

        # Validate lesson exists
        lesson = self.session.get(Lesson, available_slot_id)
        if not lesson or lesson.school_id != entry.school_id:
            raise NotFoundError(f"Lesson {available_slot_id} not found")

        entry.status = "available"
        entry.available_slot_id = available_slot_id
        entry.notified_at = datetime.utcnow()
        if notes:
            entry.notes = f"{entry.notes}\n{notes}" if entry.notes else notes

        self.session.flush()

        # Send notification to student/guardian about available slot
        self._notify_slot_available(entry, lesson)

        return entry

    def convert_to_enrollment(
        self,
        entry_id: UUID,
        converted_by_id: UUID,
        lesson_id: Optional[UUID] = None,
    ) -> WaitlistEntry:
        """
        Convert waitlist entry to enrollment - MANUAL PROCESS.
        SPEC: Secretary/admin manually converts, process is audited.
        """
        entry = self.get_waitlist_entry(entry_id)
        converted_by_id = self._normalize_uuid(converted_by_id, "converted_by_id")
        
        if entry.status not in ["waiting", "available", "notified"]:
            raise ValidationError(f"Cannot convert entry with status {entry.status}")
        
        # Validate converter is a user in the same school
        converter = self.session.get(User, converted_by_id)
        if not converter or converter.school_id != entry.school_id:
            raise NotFoundError(f"User {converted_by_id} not found")
        
        # Verify converter has permission (admin or secretary)
        if converter.role not in ["admin", "secretary"]:
            raise ValidationError("Only admin or secretary can convert waitlist entries")
        
        entry.status = "converted"
        entry.converted_by_id = converted_by_id
        entry.converted_at = datetime.utcnow()
        
        # If lesson_id provided, update available_slot_id
        if lesson_id:
            lesson_id = self._normalize_uuid(lesson_id, "lesson_id")
            lesson = self.session.get(Lesson, lesson_id)
            if not lesson or lesson.school_id != entry.school_id:
                raise NotFoundError(f"Lesson {lesson_id} not found")
            entry.available_slot_id = lesson_id
        
        self.session.flush()
        return entry

    def cancel_waitlist_entry(self, entry_id: UUID, reason: Optional[str] = None) -> WaitlistEntry:
        """Cancel a waitlist entry."""
        entry = self.get_waitlist_entry(entry_id)
        
        if entry.status in ["converted", "expired", "cancelled"]:
            raise ValidationError(f"Cannot cancel entry with status {entry.status}")
        
        entry.status = "cancelled"
        if reason:
            entry.notes = f"{entry.notes}\nCancellation reason: {reason}" if entry.notes else f"Cancellation reason: {reason}"
        
        self.session.flush()
        return entry

    def expire_old_entries(self) -> list[WaitlistEntry]:
        """
        Expire waitlist entries older than 90 days.
        SPEC: Waitlist entries expire after 90 days if not converted.
        """
        school_id = self._current_school_id()
        now = datetime.utcnow()
        
        entries = self.session.execute(
            select(WaitlistEntry).where(
                WaitlistEntry.school_id == school_id,
                WaitlistEntry.status.in_(["waiting", "available", "notified"]),
                WaitlistEntry.expires_at <= now,
            )
        ).scalars().all()
        
        expired_entries = []
        for entry in entries:
            entry.status = "expired"
            expired_entries.append(entry)
        
        self.session.flush()
        return expired_entries

    def find_available_slots(
        self,
        course_id: UUID,
        preferred_day: Optional[int] = None,
        preferred_time: Optional[time] = None,
        preferred_teacher_id: Optional[UUID] = None,
        limit: int = 10,
    ) -> list[Lesson]:
        """
        Find available lesson slots that match waitlist preferences.
        Helper method for secretary to find matching slots.
        """
        school_id = self._current_school_id()
        course_id = self._normalize_uuid(course_id, "course_id")
        
        # Find lessons for this course with available capacity
        query = select(Lesson).where(
            Lesson.school_id == school_id,
            Lesson.course_id == course_id,
            Lesson.status == "scheduled",
            Lesson.date >= datetime.now(),
        )
        
        if preferred_teacher_id:
            preferred_teacher_id = self._normalize_uuid(preferred_teacher_id, "preferred_teacher_id")
            query = query.where(Lesson.teacher_id == preferred_teacher_id)
        
        # TODO: Add logic to check available capacity
        # This would require joining with LessonStudent to count enrolled students
        
        query = query.limit(limit)
        lessons = list(self.session.execute(query).scalars().all())
        
        return lessons

    def calculate_dynamic_priority(self, entry: WaitlistEntry) -> int:
        """
        Calculate dynamic priority based on waiting time, payment history, and course demand.

        Priority calculation:
        - Base priority: 0-100 (waiting time score)
        - Payment bonus: 0-50 (payment history score)
        - Demand bonus: 0-50 (course demand score)
        - Total: 0-200 (higher = more priority)
        """
        school_id = self._current_school_id()

        # 1. Waiting time score (0-100)
        wait_days = (datetime.utcnow() - entry.requested_at).days
        # Exponential growth: more recent entries get higher priority
        wait_score = min(100, int(wait_days * 2))  # 2 points per day, max 100

        # 2. Payment history score (0-50)
        payment_score = self._calculate_payment_history_score(entry.student_id)

        # 3. Course demand score (0-50)
        demand_score = self._calculate_course_demand_score(entry.course_id)

        # Total priority (higher = more priority)
        total_priority = wait_score + payment_score + demand_score

        return total_priority

    def _calculate_payment_history_score(self, student_id: UUID) -> int:
        """Calculate payment history score for a student (0-50)."""
        from solmaior_backend.db.models.core import Payment

        # Get all payments for this student in the last 12 months
        one_year_ago = datetime.utcnow() - timedelta(days=365)

        payments = self.session.execute(
            select(Payment).where(
                Payment.student_id == student_id,
                Payment.created_at >= one_year_ago,
            )
        ).scalars().all()

        if not payments:
            return 25  # Neutral score for new students

        total_payments = len(payments)
        on_time_payments = sum(1 for p in payments if p.status == "paid" and
                              (p.paid_at and p.paid_at <= p.due_date if p.due_date else True))

        # Score based on percentage of on-time payments
        if total_payments == 0:
            return 25

        on_time_percentage = (on_time_payments / total_payments) * 100

        if on_time_percentage >= 90:
            return 50  # Excellent payment history
        elif on_time_percentage >= 75:
            return 40  # Good payment history
        elif on_time_percentage >= 50:
            return 25  # Average payment history
        else:
            return 10  # Poor payment history

    def _calculate_course_demand_score(self, course_id: UUID) -> int:
        """Calculate course demand score based on waitlist length (0-50)."""
        # Count waiting entries for this course
        waiting_count = self.session.execute(
            select(func.count(WaitlistEntry.id)).where(
                WaitlistEntry.course_id == course_id,
                WaitlistEntry.status.in_(["waiting", "available", "notified"])
            )
        ).scalar_one()

        # Higher demand = higher priority for entries in that course
        if waiting_count >= 20:
            return 50  # Very high demand
        elif waiting_count >= 10:
            return 35  # High demand
        elif waiting_count >= 5:
            return 20  # Medium demand
        elif waiting_count >= 2:
            return 10  # Low demand
        else:
            return 0   # Very low demand

    def update_priorities_batch(self) -> list[WaitlistEntry]:
        """
        Update priorities for all active waitlist entries.
        Should be called periodically (e.g., daily) via background task.
        """
        school_id = self._current_school_id()

        # Get all active waitlist entries
        entries = self.session.execute(
            select(WaitlistEntry).where(
                WaitlistEntry.school_id == school_id,
                WaitlistEntry.status.in_(["waiting", "available", "notified"])
            )
        ).scalars().all()

        updated_entries = []
        for entry in entries:
            old_priority = entry.priority
            new_priority = self.calculate_dynamic_priority(entry)

            if new_priority != old_priority:
                entry.priority = new_priority
                updated_entries.append(entry)

        self.session.flush()
        return updated_entries

    def _notify_slot_available(self, entry: WaitlistEntry, lesson: Lesson) -> None:
        """Send notification when a slot becomes available for a waitlist entry."""
        try:
            from solmaior_backend.services.communication import NotificationService
            from solmaior_backend.api.schemas.communication import NotificationCreate, NotificationChannel, NotificationType

            # Get student and guardian info
            student = self.session.get(Student, entry.student_id)
            if not student:
                return

            # Find primary guardian
            primary_guardian = None
            student_guardians = self.session.execute(
                select(StudentGuardian).where(
                    StudentGuardian.student_id == entry.student_id,
                    StudentGuardian.is_primary == True
                )
            ).scalars().all()

            if student_guardians:
                primary_guardian = self.session.get(Guardian, student_guardians[0].guardian_id)

            # Get recipient (student if they have email, otherwise guardian)
            recipient_id = None
            recipient_type = None

            if student.email:
                recipient_id = student.user_id
                recipient_type = "student"
            elif primary_guardian and primary_guardian.email:
                recipient_id = primary_guardian.user_id
                recipient_type = "guardian"

            if not recipient_id:
                return  # No email available

            # Get course and teacher info for the message
            course = self.session.get(Course, entry.course_id)
            teacher = self.session.get(Teacher, lesson.teacher_id)

            # Create notification
            notification_data = NotificationCreate(
                recipient_id=recipient_id,
                recipient_type=recipient_type,
                notification_type=NotificationType.INFO,
                title="Lesson Slot Available",
                content=f"A lesson slot has become available for {course.name if course else 'your course'} with {teacher.name if teacher else 'a teacher'} on {lesson.date.strftime('%B %d, %Y')} at {lesson.start_time.strftime('%I:%M %p')}. Please contact the school to confirm your enrollment.",
                channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                scheduled_at=None,  # Send immediately
                metadata={
                    "waitlist_entry_id": str(entry.id),
                    "lesson_id": str(lesson.id),
                    "course_id": str(entry.course_id),
                    "student_id": str(entry.student_id),
                }
            )

            # Use NotificationService to create and send notification
            notification_service = NotificationService(self.session)
            notification_service.create_notification(notification_data, entry.school_id)

        except Exception as e:
            # Log error but don't fail the main operation
            print(f"Failed to send slot availability notification: {e}")

    def get_waitlist_stats(
        self,
        course_id: Optional[UUID] = None,
    ) -> dict:
        """Get waitlist statistics."""
        school_id = self._current_school_id()

        query = select(WaitlistEntry).where(WaitlistEntry.school_id == school_id)

        if course_id:
            course_id = self._normalize_uuid(course_id, "course_id")
            query = query.where(WaitlistEntry.course_id == course_id)

        entries = self.session.execute(query).scalars().all()

        total = len(entries)
        waiting = sum(1 for e in entries if e.status == "waiting")
        available = sum(1 for e in entries if e.status == "available")
        notified = sum(1 for e in entries if e.status == "notified")
        converted = sum(1 for e in entries if e.status == "converted")
        expired = sum(1 for e in entries if e.status == "expired")
        cancelled = sum(1 for e in entries if e.status == "cancelled")

        # Calculate average wait time for converted entries
        converted_entries = [e for e in entries if e.status == "converted" and e.converted_at]
        if converted_entries:
            wait_days = [
                (e.converted_at - e.requested_at).days
                for e in converted_entries
            ]
            avg_wait_days = sum(wait_days) / len(wait_days)
        else:
            avg_wait_days = None

        # Calculate conversion rate
        conversion_rate = (converted / total * 100) if total > 0 else None

        # Calculate average priority
        active_entries = [e for e in entries if e.status in ["waiting", "available", "notified"]]
        avg_priority = None
        if active_entries:
            priorities = [e.priority for e in active_entries]
            avg_priority = sum(priorities) / len(priorities)

        stats = {
            "total_entries": total,
            "waiting_count": waiting,
            "available_count": available,
            "notified_count": notified,
            "converted_count": converted,
            "expired_count": expired,
            "cancelled_count": cancelled,
            "average_wait_days": avg_wait_days,
            "conversion_rate": conversion_rate,
            "average_priority": avg_priority,
        }

        return stats
