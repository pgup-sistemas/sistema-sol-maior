"""Service for managing lesson reschedules."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from solmaior_backend.db.models.extended import LessonReschedule
from solmaior_backend.db.models.core import Lesson, User, Room, Course, Teacher
from solmaior_backend.db.models.extended import Ticket
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.scheduling import SchedulingService


class RescheduleService(TenantService):
    """Service for lesson reschedule management."""

    def create_reschedule_request(
        self,
        original_lesson_id: UUID,
        requested_by_id: UUID,
        initiated_by: str,
        justification: str,
        new_date: Optional[date] = None,
        new_start_time: Optional[time] = None,
        new_end_time: Optional[time] = None,
        new_room_id: Optional[UUID] = None,
        ticket_id: Optional[UUID] = None,
    ) -> LessonReschedule:
        """Create a new reschedule request."""
        school_id = self._current_school_id()
        original_lesson_id = self._normalize_uuid(original_lesson_id, "original_lesson_id")
        requested_by_id = self._normalize_uuid(requested_by_id, "requested_by_id")
        
        # Validate original lesson
        original_lesson = self.session.get(Lesson, original_lesson_id)
        if not original_lesson or original_lesson.school_id != school_id:
            raise NotFoundError(f"Lesson {original_lesson_id} not found")
        
        # Validate requester
        requester = self.session.get(User, requested_by_id)
        if not requester or requester.school_id != school_id:
            raise NotFoundError(f"User {requested_by_id} not found")
        
        # Validate initiated_by
        if initiated_by not in ["student", "teacher", "school"]:
            raise ValidationError("Invalid initiated_by value")
        
        # Validate justification length
        if len(justification) < 10:
            raise ValidationError("Justification must be at least 10 characters")
        
        # Validate ticket if provided
        if ticket_id:
            ticket_id = self._normalize_uuid(ticket_id, "ticket_id")
            ticket = self.session.get(Ticket, ticket_id)
            if not ticket or ticket.school_id != school_id:
                raise NotFoundError(f"Ticket {ticket_id} not found")
        
        # Validate new times
        if new_start_time and new_end_time:
            if new_end_time <= new_start_time:
                raise ValidationError("End time must be after start time")

        # Check for scheduling conflicts if new times are provided
        if new_date or new_start_time or new_end_time or new_room_id:
            conflicts = self.check_reschedule_conflicts(
                original_lesson_id=original_lesson_id,
                new_date=new_date,
                new_start_time=new_start_time,
                new_end_time=new_end_time,
                new_room_id=new_room_id,
            )
            if conflicts["has_conflicts"]:
                conflict_details = "; ".join(conflicts["details"])
                raise ValidationError(f"Conflitos detectados no reagendamento: {conflict_details}")

        # Check if lesson already has pending reschedule
        existing = self.session.execute(
            select(LessonReschedule).where(
                LessonReschedule.school_id == school_id,
                LessonReschedule.original_lesson_id == original_lesson_id,
                LessonReschedule.approval_status == "pending",
            )
        ).scalar_one_or_none()

        if existing:
            raise ValidationError("Lesson already has a pending reschedule request")
        
        reschedule = LessonReschedule(
            school_id=school_id,
            original_lesson_id=original_lesson_id,
            requested_by_id=requested_by_id,
            initiated_by=initiated_by,
            justification=justification,
            new_date=new_date,
            new_start_time=new_start_time,
            new_end_time=new_end_time,
            new_room_id=new_room_id,
            ticket_id=ticket_id,
            approval_status="pending",
        )
        
        self.session.add(reschedule)
        self.session.flush()
        return reschedule

    def get_reschedule(self, reschedule_id: UUID) -> LessonReschedule:
        """Get a reschedule request by ID."""
        school_id = self._current_school_id()
        reschedule_id = self._normalize_uuid(reschedule_id, "reschedule_id")
        
        reschedule = self.session.execute(
            select(LessonReschedule).where(
                LessonReschedule.id == reschedule_id,
                LessonReschedule.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not reschedule:
            raise NotFoundError(f"Reschedule request {reschedule_id} not found")
        
        return reschedule

    def list_reschedules(
        self,
        approval_status: Optional[str] = None,
        initiated_by: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[LessonReschedule], int]:
        """List reschedule requests with pagination."""
        school_id = self._current_school_id()
        
        query = select(LessonReschedule).where(LessonReschedule.school_id == school_id)
        
        if approval_status:
            query = query.where(LessonReschedule.approval_status == approval_status)
        
        if initiated_by:
            query = query.where(LessonReschedule.initiated_by == initiated_by)
        
        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.execute(count_query).scalar_one()
        
        # Get items
        query = query.order_by(LessonReschedule.created_at.desc()).limit(limit).offset(offset)
        reschedules = list(self.session.execute(query).scalars().all())
        
        return reschedules, total

    def update_reschedule(self, reschedule_id: UUID, **updates) -> LessonReschedule:
        """Update a reschedule request (only if still pending)."""
        reschedule = self.get_reschedule(reschedule_id)
        
        if reschedule.approval_status != "pending":
            raise ValidationError("Cannot update non-pending reschedule request")
        
        allowed_fields = {
            "justification", "new_date", "new_start_time",
            "new_end_time", "new_room_id"
        }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(reschedule, field, value)
        
        self.session.flush()
        return reschedule

    def approve_reschedule(
        self,
        reschedule_id: UUID,
        approved_by_id: UUID,
        create_new_lesson: bool = True,
        override_date: Optional[date] = None,
        override_start_time: Optional[time] = None,
        override_end_time: Optional[time] = None,
        override_room_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ) -> LessonReschedule:
        """
        Approve a reschedule request.
        Optionally creates the new lesson automatically.
        """
        reschedule = self.get_reschedule(reschedule_id)
        approved_by_id = self._normalize_uuid(approved_by_id, "approved_by_id")
        
        if reschedule.approval_status != "pending":
            raise ValidationError(f"Cannot approve reschedule with status {reschedule.approval_status}")
        
        # Validate approver
        approver = self.session.get(User, approved_by_id)
        if not approver or approver.school_id != reschedule.school_id:
            raise NotFoundError(f"User {approved_by_id} not found")
        
        # Verify approver has permission
        if approver.role not in ["admin", "secretary", "teacher"]:
            raise ValidationError("Only admin, secretary, or teacher can approve reschedules")
        
        # Get original lesson
        original_lesson = self.session.get(Lesson, reschedule.original_lesson_id)
        
        # Use overrides if provided, otherwise use requested values
        final_date = override_date or reschedule.new_date or original_lesson.date.date()
        final_start_time = override_start_time or reschedule.new_start_time or original_lesson.start_time
        final_end_time = override_end_time or reschedule.new_end_time or original_lesson.end_time
        final_room_id = override_room_id or reschedule.new_room_id or original_lesson.room_id
        
        new_lesson = None
        if create_new_lesson:
            # Create the new lesson
            new_lesson = Lesson(
                school_id=reschedule.school_id,
                course_id=original_lesson.course_id,
                teacher_id=original_lesson.teacher_id,
                room_id=final_room_id,
                date=datetime.combine(final_date, final_start_time),
                start_time=final_start_time,
                end_time=final_end_time,
                status="scheduled",
                lesson_type=original_lesson.lesson_type,
                title=f"{original_lesson.title} (Rescheduled)",
                description=f"Rescheduled from {original_lesson.date}",
            )
            
            self.session.add(new_lesson)
            self.session.flush()
            
            # Cancel original lesson
            original_lesson.status = "cancelled"
            
            reschedule.new_lesson_id = new_lesson.id
        
        # Update reschedule
        reschedule.approval_status = "approved"
        reschedule.approved_by_id = approved_by_id
        reschedule.approved_at = datetime.utcnow()
        
        # Store final values
        reschedule.new_date = final_date
        reschedule.new_start_time = final_start_time
        reschedule.new_end_time = final_end_time
        reschedule.new_room_id = final_room_id
        
        if notes:
            reschedule.justification = f"{reschedule.justification}\n\nApproval notes: {notes}"
        
        self.session.flush()
        return reschedule

    def decline_reschedule(
        self,
        reschedule_id: UUID,
        declined_by_id: UUID,
        reason_for_decline: str,
        offer_alternatives: Optional[list[datetime]] = None,
    ) -> LessonReschedule:
        """Decline a reschedule request."""
        reschedule = self.get_reschedule(reschedule_id)
        declined_by_id = self._normalize_uuid(declined_by_id, "declined_by_id")
        
        if reschedule.approval_status != "pending":
            raise ValidationError(f"Cannot decline reschedule with status {reschedule.approval_status}")
        
        # Validate decliner
        decliner = self.session.get(User, declined_by_id)
        if not decliner or decliner.school_id != reschedule.school_id:
            raise NotFoundError(f"User {declined_by_id} not found")
        
        # Verify decliner has permission
        if decliner.role not in ["admin", "secretary", "teacher"]:
            raise ValidationError("Only admin, secretary, or teacher can decline reschedules")
        
        if len(reason_for_decline) < 10:
            raise ValidationError("Decline reason must be at least 10 characters")
        
        reschedule.approval_status = "declined"
        reschedule.approved_by_id = declined_by_id  # Track who declined
        reschedule.approved_at = datetime.utcnow()
        reschedule.reason_for_decline = reason_for_decline
        
        if offer_alternatives:
            # Store alternatives in justification field as JSON-like string
            alternatives_str = "\n".join([dt.isoformat() for dt in offer_alternatives])
            reschedule.reason_for_decline = f"{reason_for_decline}\n\nAlternatives offered:\n{alternatives_str}"
        
        self.session.flush()
        return reschedule

    def get_reschedule_stats(self) -> dict:
        """Get reschedule statistics."""
        school_id = self._current_school_id()
        
        reschedules = self.session.execute(
            select(LessonReschedule).where(LessonReschedule.school_id == school_id)
        ).scalars().all()
        
        total = len(reschedules)
        pending = sum(1 for r in reschedules if r.approval_status == "pending")
        approved = sum(1 for r in reschedules if r.approval_status == "approved")
        declined = sum(1 for r in reschedules if r.approval_status == "declined")
        
        approval_rate = (approved / total * 100) if total > 0 else None
        
        # Calculate average response time
        processed = [r for r in reschedules if r.approval_status != "pending" and r.approved_at]
        if processed:
            response_times = [
                (r.approved_at - r.created_at).total_seconds() / 3600  # hours
                for r in processed
            ]
            avg_response_time = sum(response_times) / len(response_times)
        else:
            avg_response_time = None
        
        # Count by initiator
        by_initiator = {
            "student": sum(1 for r in reschedules if r.initiated_by == "student"),
            "teacher": sum(1 for r in reschedules if r.initiated_by == "teacher"),
            "school": sum(1 for r in reschedules if r.initiated_by == "school"),
        }
        
        stats = {
            "total_requests": total,
            "pending_count": pending,
            "approved_count": approved,
            "declined_count": declined,
            "approval_rate": approval_rate,
            "average_response_time_hours": avg_response_time,
            "by_initiator": by_initiator,
        }

        return stats

    def check_reschedule_conflicts(
        self,
        original_lesson_id: UUID,
        new_date: Optional[date] = None,
        new_start_time: Optional[time] = None,
        new_end_time: Optional[time] = None,
        new_room_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """
        Check for conflicts when rescheduling a lesson.
        Returns conflict information and validation status.
        """
        school_id = self._current_school_id()

        # Get original lesson
        original_lesson = self.session.get(Lesson, original_lesson_id)
        if not original_lesson or original_lesson.school_id != school_id:
            raise NotFoundError(f"Lesson {original_lesson_id} not found")

        # Use provided values or fall back to original lesson values
        final_date = new_date or original_lesson.date.date()
        final_start_time = new_start_time or original_lesson.start_time
        final_end_time = new_end_time or original_lesson.end_time
        final_room_id = new_room_id or original_lesson.room_id

        conflicts = {
            "has_conflicts": False,
            "teacher_conflict": False,
            "room_conflict": False,
            "buffer_conflict": False,
            "capacity_conflict": False,
            "details": [],
        }

        # Create scheduling service instance
        scheduling_service = SchedulingService(self.session)

        # Prepare lesson draft for validation
        draft_payload = {
            "course_id": original_lesson.course_id,
            "teacher_id": original_lesson.teacher_id,
            "room_id": final_room_id,
            "date": final_date,
            "start_time": final_start_time,
            "end_time": final_end_time,
            "duration": original_lesson.duration,
            "is_group": original_lesson.is_group,
            "max_students": original_lesson.max_students,
            "lesson_id": original_lesson.id,  # Exclude self from conflict checks
        }

        try:
            # Try to create a draft - this will run all validation checks
            draft = scheduling_service.draft_lesson(draft_payload)
            return conflicts  # No conflicts found
        except ValidationError as e:
            # Parse the validation error to identify specific conflicts
            error_msg = str(e).lower()

            if "professor indisponível" in error_msg or "teacher" in error_msg:
                conflicts["teacher_conflict"] = True
                conflicts["has_conflicts"] = True
                conflicts["details"].append("Professor não está disponível neste horário")

            if "sala já ocupada" in error_msg or "room" in error_msg:
                conflicts["room_conflict"] = True
                conflicts["has_conflicts"] = True
                conflicts["details"].append("Sala já está ocupada neste horário")

            if "intervalo mínimo" in error_msg or "buffer" in error_msg:
                conflicts["buffer_conflict"] = True
                conflicts["has_conflicts"] = True
                conflicts["details"].append("Professor precisa de intervalo mínimo entre aulas")

            if "capacidade" in error_msg or "capacity" in error_msg:
                conflicts["capacity_conflict"] = True
                conflicts["has_conflicts"] = True
                conflicts["details"].append("Capacidade da sala excedida")

            if not conflicts["has_conflicts"]:
                # Generic conflict
                conflicts["has_conflicts"] = True
                conflicts["details"].append(str(e))

        return conflicts

    def suggest_alternative_times(
        self,
        original_lesson_id: UUID,
        preferred_date: Optional[date] = None,
        days_ahead: int = 7,
        max_suggestions: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Suggest alternative times for rescheduling a lesson.
        Returns a list of available time slots.
        """
        school_id = self._current_school_id()

        # Get original lesson
        original_lesson = self.session.get(Lesson, original_lesson_id)
        if not original_lesson or original_lesson.school_id != school_id:
            raise NotFoundError(f"Lesson {original_lesson_id} not found")

        suggestions = []
        scheduling_service = SchedulingService(self.session)

        # Start from preferred date or tomorrow
        start_date = preferred_date or (date.today() + timedelta(days=1))
        end_date = start_date + timedelta(days=days_ahead)

        current_date = start_date
        while current_date <= end_date and len(suggestions) < max_suggestions:
            # Try different time slots on this date
            time_slots = self._generate_time_slots(original_lesson.start_time, original_lesson.duration)

            for start_time in time_slots:
                end_time = self._add_minutes_to_time(start_time, original_lesson.duration)

                # Check if this slot works
                conflicts = self.check_reschedule_conflicts(
                    original_lesson_id=original_lesson_id,
                    new_date=current_date,
                    new_start_time=start_time,
                    new_end_time=end_time,
                    new_room_id=original_lesson.room_id,
                )

                if not conflicts["has_conflicts"]:
                    suggestions.append({
                        "date": current_date.isoformat(),
                        "start_time": start_time.isoformat(),
                        "end_time": end_time.isoformat(),
                        "day_of_week": current_date.strftime("%A"),
                        "formatted_date": current_date.strftime("%d/%m/%Y"),
                    })

                    if len(suggestions) >= max_suggestions:
                        break

            current_date += timedelta(days=1)

        return suggestions

    def _generate_time_slots(self, base_time: time, duration: int) -> List[time]:
        """Generate alternative time slots around a base time."""
        slots = []

        # Try slots from 1 hour before to 3 hours after
        start_hour = base_time.hour - 1
        end_hour = base_time.hour + 3

        for hour in range(max(8, start_hour), min(19, end_hour + 1)):  # Business hours 8-19
            for minute in [0, 15, 30, 45]:  # 15-minute intervals
                slot_time = time(hour=hour, minute=minute)
                slots.append(slot_time)

        return slots

    def _add_minutes_to_time(self, base_time: time, minutes: int) -> time:
        """Add minutes to a time object."""
        from datetime import datetime
        dummy_dt = datetime.combine(date.today(), base_time) + timedelta(minutes=minutes)
        return dummy_dt.time()
