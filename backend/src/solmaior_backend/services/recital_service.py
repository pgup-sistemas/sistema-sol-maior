"""Service for managing recitals and recital participants."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from solmaior_backend.db.models.extended import (
    Recital,
    RecitalParticipant,
    RecitalWaitlist,
)
from solmaior_backend.db.models.core import Student, Guardian, User
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError


class RecitalService(TenantService):
    """Service for recital and participant management."""

    # ===== RECITAL METHODS =====

    def create_recital(
        self,
        title: str,
        date: datetime,
        location: str,
        created_by_id: UUID,
        description: Optional[str] = None,
        address: Optional[str] = None,
        recital_type: str = "mixed",
        capacity: Optional[int] = None,
        base_fee: Decimal = Decimal("0.00"),
        registration_deadline: Optional[datetime] = None,
        poster_url: Optional[str] = None,
        program_pdf_url: Optional[str] = None,
    ) -> Recital:
        """Create a new recital."""
        school_id = self._current_school_id()
        created_by_id = self._normalize_uuid(created_by_id, "created_by_id")
        
        # Validate creator
        creator = self.session.get(User, created_by_id)
        if not creator or creator.school_id != school_id:
            raise NotFoundError(f"User {created_by_id} not found")
        
        # Validate dates
        if registration_deadline and registration_deadline >= date:
            raise ValidationError("Registration deadline must be before recital date")
        
        if recital_type not in ["individual", "group", "mixed"]:
            raise ValidationError("Invalid recital type")
        
        recital = Recital(
            school_id=school_id,
            title=title,
            description=description,
            date=date,
            location=location,
            address=address,
            type=recital_type,
            capacity=capacity,
            base_fee=base_fee,
            registration_deadline=registration_deadline,
            status="draft",
            poster_url=poster_url,
            program_pdf_url=program_pdf_url,
            created_by_id=created_by_id,
        )
        
        self.session.add(recital)
        self.session.flush()
        return recital

    def get_recital(self, recital_id: UUID) -> Recital:
        """Get a recital by ID."""
        school_id = self._current_school_id()
        recital_id = self._normalize_uuid(recital_id, "recital_id")
        
        recital = self.session.execute(
            select(Recital).where(
                Recital.id == recital_id,
                Recital.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not recital:
            raise NotFoundError(f"Recital {recital_id} not found")
        
        return recital

    def list_recitals(
        self,
        school_id: Optional[UUID] = None,
        page: int = 1,
        per_page: int = 20,
        status: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ):
        """List recitals with filters for views."""
        if school_id is None:
            school_id = self._current_school_id()

        query = select(Recital).where(Recital.school_id == school_id)

        # Apply filters
        if status:
            query = query.where(Recital.status == status)
        if date_from:
            query = query.where(Recital.date >= date_from)
        if date_to:
            query = query.where(Recital.date <= date_to)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.session.scalar(count_query)

        # Apply pagination and ordering
        query = query.order_by(Recital.date.desc())
        query = query.offset((page - 1) * per_page).limit(per_page)

        recitals = self.session.execute(query).scalars().all()

        # Return pagination object
        class PaginationResult:
            def __init__(self, items, total, page, per_page):
                self.items = items
                self.total = total
                self.page = page
                self.per_page = per_page
                self.pages = (total + per_page - 1) // per_page

        return PaginationResult(list(recitals), total, page, per_page)

    def update_recital(self, recital_id: UUID, **updates) -> Recital:
        """Update a recital."""
        recital = self.get_recital(recital_id)
        
        allowed_fields = {
            "title", "description", "date", "location", "address",
            "type", "capacity", "base_fee", "registration_deadline",
            "status", "poster_url", "program_pdf_url"
        }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(recital, field, value)
        
        self.session.flush()
        return recital

    def publish_recital(self, recital_id: UUID) -> Recital:
        """Publish a draft recital."""
        recital = self.get_recital(recital_id)
        
        if recital.status != "draft":
            raise ValidationError(f"Cannot publish recital with status {recital.status}")
        
        recital.status = "published"
        self.session.flush()
        return recital

    def open_registrations(self, recital_id: UUID) -> Recital:
        """Open registrations for a recital."""
        recital = self.get_recital(recital_id)
        
        if recital.status not in ["published"]:
            raise ValidationError("Recital must be published to open registrations")
        
        recital.status = "registrations_open"
        self.session.flush()
        return recital

    def close_registrations(self, recital_id: UUID) -> Recital:
        """Close registrations for a recital."""
        recital = self.get_recital(recital_id)
        
        if recital.status != "registrations_open":
            raise ValidationError("Registrations must be open to close them")
        
        recital.status = "registrations_closed"
        self.session.flush()
        return recital

    def complete_recital(self, recital_id: UUID) -> Recital:
        """Mark recital as completed."""
        recital = self.get_recital(recital_id)
        
        if recital.date > datetime.utcnow():
            raise ValidationError("Cannot complete a future recital")
        
        recital.status = "completed"
        self.session.flush()
        return recital

    def cancel_recital(self, recital_id: UUID) -> Recital:
        """Cancel a recital."""
        recital = self.get_recital(recital_id)
        
        if recital.status == "completed":
            raise ValidationError("Cannot cancel a completed recital")
        
        recital.status = "cancelled"
        self.session.flush()
        return recital

    # ===== PARTICIPANT METHODS =====

    def register_participant(
        self,
        recital_id: UUID,
        student_id: UUID,
        guardian_id: UUID,
        performance_type: str = "solo",
        piece_title: Optional[str] = None,
        piece_composer: Optional[str] = None,
        additional_fee: Decimal = Decimal("0.00"),
        notes: Optional[str] = None,
    ) -> RecitalParticipant | RecitalWaitlist:
        """Register a student as participant in a recital or add to waitlist if full."""
        recital = self.get_recital(recital_id)
        student_id = self._normalize_uuid(student_id, "student_id")
        guardian_id = self._normalize_uuid(guardian_id, "guardian_id")

        # Check recital status
        if recital.status not in ["registrations_open", "published"]:
            raise ValidationError(f"Cannot register for recital with status {recital.status}")

        # Check registration deadline
        if recital.registration_deadline and datetime.utcnow() > recital.registration_deadline:
            raise ValidationError("Registration deadline has passed")

        # Validate student
        student = self.session.get(Student, student_id)
        if not student or student.school_id != recital.school_id:
            raise NotFoundError(f"Student {student_id} not found")

        # Validate guardian
        guardian = self.session.get(Guardian, guardian_id)
        if not guardian or guardian.school_id != recital.school_id:
            raise NotFoundError(f"Guardian {guardian_id} not found")

        # Check if already registered or on waitlist
        existing_participant = self.session.execute(
            select(RecitalParticipant).where(
                RecitalParticipant.recital_id == recital_id,
                RecitalParticipant.student_id == student_id,
                RecitalParticipant.confirmation_status != "declined",
            )
        ).scalar_one_or_none()

        existing_waitlist = self.session.execute(
            select(RecitalWaitlist).where(
                RecitalWaitlist.recital_id == recital_id,
                RecitalWaitlist.student_id == student_id,
                RecitalWaitlist.status.in_(["waiting", "notified"]),
            )
        ).scalar_one_or_none()

        if existing_participant or existing_waitlist:
            raise ValidationError("Student is already registered for this recital")

        if performance_type not in ["solo", "group", "ensemble"]:
            raise ValidationError("Invalid performance type")

        # Check capacity and decide whether to register directly or add to waitlist
        if recital.capacity:
            current_count = self.session.execute(
                select(func.count()).select_from(RecitalParticipant).where(
                    RecitalParticipant.recital_id == recital_id,
                    RecitalParticipant.confirmation_status.in_(["invited", "confirmed"]),
                )
            ).scalar_one()

            if current_count >= recital.capacity:
                # Add to waitlist
                return self._add_to_waitlist(
                    recital_id=recital_id,
                    student_id=student_id,
                    guardian_id=guardian_id,
                    performance_type=performance_type,
                    piece_title=piece_title,
                    piece_composer=piece_composer,
                    additional_fee=additional_fee,
                    notes=notes,
                )

        # Register directly as participant
        participant = RecitalParticipant(
            recital_id=recital_id,
            student_id=student_id,
            guardian_id=guardian_id,
            performance_type=performance_type,
            piece_title=piece_title,
            piece_composer=piece_composer,
            confirmation_status="invited",
            payment_status="pending",
            additional_fee=additional_fee,
            notes=notes,
        )

        self.session.add(participant)
        self.session.flush()

        # Check if we need to notify about capacity changes
        self._check_capacity_notifications(recital)

        return participant

    def get_participant(self, participant_id: UUID) -> RecitalParticipant:
        """Get a recital participant by ID."""
        school_id = self._current_school_id()
        participant_id = self._normalize_uuid(participant_id, "participant_id")
        
        participant = self.session.execute(
            select(RecitalParticipant)
            .join(Recital)
            .where(
                RecitalParticipant.id == participant_id,
                Recital.school_id == school_id,
            )
        ).scalar_one_or_none()
        
        if not participant:
            raise NotFoundError(f"Participant {participant_id} not found")
        
        return participant

    def list_participants(
        self,
        recital_id: UUID,
        confirmation_status: Optional[str] = None,
    ) -> list[RecitalParticipant]:
        """List participants for a recital."""
        recital_id = self._normalize_uuid(recital_id, "recital_id")

        # Verify recital exists
        self.get_recital(recital_id)

        query = select(RecitalParticipant).where(
            RecitalParticipant.recital_id == recital_id
        )

        if confirmation_status:
            query = query.where(RecitalParticipant.confirmation_status == confirmation_status)

        query = query.order_by(RecitalParticipant.performance_order, RecitalParticipant.created_at)

        participants = list(self.session.execute(query).scalars().all())
        return participants

    # ===== LEGACY COMPATIBILITY METHODS =====

    def get_recital_details(self, recital_id: UUID, school_id: UUID) -> Recital:
        """Get recital details (legacy compatibility)."""
        return self.get_recital(recital_id)

    def get_participants(self, recital_id: UUID) -> list[RecitalParticipant]:
        """Get participants for a recital (legacy compatibility)."""
        return self.list_participants(recital_id)

    def add_participant(self, recital_id: UUID, student_id: UUID, school_id: UUID) -> bool:
        """Add participant to recital (legacy compatibility)."""
        try:
            # Get guardian for the student (simplified - get first guardian)
            from solmaior_backend.db.models.core import StudentGuardian
            guardian_link = self.session.execute(
                select(StudentGuardian).where(
                    StudentGuardian.student_id == student_id,
                    StudentGuardian.is_primary == True
                )
            ).scalar_one_or_none()

            if not guardian_link:
                return False

            self.register_participant(
                recital_id=recital_id,
                student_id=student_id,
                guardian_id=guardian_link.guardian_id
            )
            return True
        except Exception:
            return False

    def remove_participant(self, participant_id: UUID, school_id: UUID) -> bool:
        """Remove participant from recital (legacy compatibility)."""
        try:
            participant = self.get_participant(participant_id)
            # Instead of deleting, mark as declined
            participant.confirmation_status = "declined"
            self.session.flush()

            # Check if capacity opened up
            recital = self.get_recital(participant.recital_id)
            self._check_capacity_notifications(recital)

            return True
        except Exception:
            return False

    def update_participant(self, participant_id: UUID, **updates) -> RecitalParticipant:
        """Update a participant."""
        participant = self.get_participant(participant_id)
        
        allowed_fields = {
            "performance_type", "performance_order", "piece_title",
            "piece_composer", "additional_fee", "payment_status", "notes"
        }
        
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(participant, field, value)
        
        self.session.flush()
        return participant

    def confirm_participant(self, participant_id: UUID) -> RecitalParticipant:
        """Confirm a participant."""
        participant = self.get_participant(participant_id)
        
        if participant.confirmation_status == "confirmed":
            raise ValidationError("Participant already confirmed")
        
        participant.confirmation_status = "confirmed"
        participant.confirmed_at = datetime.utcnow()
        self.session.flush()
        return participant

    def decline_participant(self, participant_id: UUID) -> RecitalParticipant:
        """Decline a participant."""
        participant = self.get_participant(participant_id)
        
        participant.confirmation_status = "declined"
        self.session.flush()
        return participant

    def mark_payment_paid(self, participant_id: UUID, payment_id: Optional[UUID] = None) -> RecitalParticipant:
        """Mark participant payment as paid."""
        participant = self.get_participant(participant_id)
        
        participant.payment_status = "paid"
        if payment_id:
            participant.payment_id = self._normalize_uuid(payment_id, "payment_id")
        
        self.session.flush()
        return participant

    def get_recital_stats(self) -> dict:
        """Get recital statistics."""
        school_id = self._current_school_id()
        
        recitals = self.session.execute(
            select(Recital).where(Recital.school_id == school_id)
        ).scalars().all()
        
        now = datetime.utcnow()
        upcoming = [r for r in recitals if r.date >= now]
        past = [r for r in recitals if r.date < now]
        
        # Count participants
        total_participants = self.session.execute(
            select(func.count()).select_from(RecitalParticipant)
            .join(Recital)
            .where(Recital.school_id == school_id)
        ).scalar_one()
        
        # Calculate revenue
        total_revenue = self.session.execute(
            select(func.sum(RecitalParticipant.additional_fee))
            .select_from(RecitalParticipant)
            .join(Recital)
            .where(
                Recital.school_id == school_id,
                RecitalParticipant.payment_status == "paid"
            )
        ).scalar_one() or Decimal("0.00")
        
        stats = {
            "total_recitals": len(recitals),
            "upcoming_count": len(upcoming),
            "past_count": len(past),
            "draft_count": sum(1 for r in recitals if r.status == "draft"),
            "published_count": sum(1 for r in recitals if r.status in ["published", "registrations_open"]),
            "total_participants": total_participants,
            "average_participants_per_recital": total_participants / len(recitals) if recitals else 0,
            "total_revenue": total_revenue,
        }

        return stats

    # ===== WAITLIST METHODS =====

    def _add_to_waitlist(
        self,
        recital_id: UUID,
        student_id: UUID,
        guardian_id: UUID,
        performance_type: str = "solo",
        piece_title: Optional[str] = None,
        piece_composer: Optional[str] = None,
        additional_fee: Decimal = Decimal("0.00"),
        notes: Optional[str] = None,
    ) -> RecitalWaitlist:
        """Add a student to the recital waitlist."""
        from datetime import timedelta

        # Set expiration (90 days from now)
        expires_at = datetime.utcnow() + timedelta(days=90)

        waitlist_entry = RecitalWaitlist(
            recital_id=recital_id,
            student_id=student_id,
            guardian_id=guardian_id,
            status="waiting",
            priority=self._calculate_waitlist_priority(student_id),
            performance_type=performance_type,
            piece_title=piece_title,
            piece_composer=piece_composer,
            additional_fee=additional_fee,
            expires_at=expires_at,
            notes=notes,
        )

        self.session.add(waitlist_entry)
        self.session.flush()

        # Send notification about being added to waitlist
        self._notify_waitlist_addition(waitlist_entry)

        return waitlist_entry

    def get_waitlist_entries(self, recital_id: UUID) -> list[RecitalWaitlist]:
        """Get all active waitlist entries for a recital."""
        recital_id = self._normalize_uuid(recital_id, "recital_id")

        # Verify recital exists
        self.get_recital(recital_id)

        query = select(RecitalWaitlist).where(
            RecitalWaitlist.recital_id == recital_id,
            RecitalWaitlist.status.in_(["waiting", "notified"]),
        ).order_by(RecitalWaitlist.priority.desc(), RecitalWaitlist.requested_at.asc())

        entries = list(self.session.execute(query).scalars().all())
        return entries

    def convert_waitlist_to_participant(
        self,
        waitlist_entry_id: UUID,
        converted_by_id: UUID,
    ) -> RecitalParticipant:
        """Convert a waitlist entry to a confirmed participant."""
        waitlist_entry = self.session.execute(
            select(RecitalWaitlist).where(RecitalWaitlist.id == waitlist_entry_id)
        ).scalar_one_or_none()

        if not waitlist_entry:
            raise NotFoundError(f"Waitlist entry {waitlist_entry_id} not found")

        if waitlist_entry.status not in ["waiting", "notified"]:
            raise ValidationError(f"Cannot convert waitlist entry with status {waitlist_entry.status}")

        # Check if there's still capacity
        recital = self.get_recital(waitlist_entry.recital_id)
        if recital.capacity:
            current_count = self.session.execute(
                select(func.count()).select_from(RecitalParticipant).where(
                    RecitalParticipant.recital_id == recital.id,
                    RecitalParticipant.confirmation_status.in_(["invited", "confirmed"]),
                )
            ).scalar_one()

            if current_count >= recital.capacity:
                raise ValidationError("Recital is still at full capacity")

        # Create participant
        participant = RecitalParticipant(
            recital_id=waitlist_entry.recital_id,
            student_id=waitlist_entry.student_id,
            guardian_id=waitlist_entry.guardian_id,
            performance_type=waitlist_entry.performance_type,
            piece_title=waitlist_entry.piece_title,
            piece_composer=waitlist_entry.piece_composer,
            confirmation_status="confirmed",
            payment_status="pending",
            additional_fee=waitlist_entry.additional_fee,
            notes=waitlist_entry.notes,
        )

        self.session.add(participant)

        # Update waitlist entry
        waitlist_entry.status = "converted"
        waitlist_entry.converted_at = datetime.utcnow()
        waitlist_entry.converted_to_participant_id = participant.id

        self.session.flush()

        # Send notification
        self._notify_waitlist_conversion(waitlist_entry, participant)

        return participant

    def remove_from_waitlist(self, waitlist_entry_id: UUID, reason: Optional[str] = None) -> RecitalWaitlist:
        """Remove an entry from the waitlist."""
        waitlist_entry = self.session.execute(
            select(RecitalWaitlist).where(RecitalWaitlist.id == waitlist_entry_id)
        ).scalar_one_or_none()

        if not waitlist_entry:
            raise NotFoundError(f"Waitlist entry {waitlist_entry_id} not found")

        if waitlist_entry.status in ["converted", "expired", "cancelled"]:
            raise ValidationError(f"Cannot remove waitlist entry with status {waitlist_entry.status}")

        waitlist_entry.status = "cancelled"
        if reason:
            waitlist_entry.notes = f"{waitlist_entry.notes or ''}\nCancellation reason: {reason}".strip()

        self.session.flush()
        return waitlist_entry

    # ===== CAPACITY MANAGEMENT METHODS =====

    def get_recital_capacity_info(self, recital_id: UUID) -> dict:
        """Get detailed capacity information for a recital."""
        recital = self.get_recital(recital_id)

        # Count confirmed participants
        confirmed_count = self.session.execute(
            select(func.count()).select_from(RecitalParticipant).where(
                RecitalParticipant.recital_id == recital_id,
                RecitalParticipant.confirmation_status.in_(["invited", "confirmed"]),
            )
        ).scalar_one()

        # Count waitlist entries
        waitlist_count = self.session.execute(
            select(func.count()).select_from(RecitalWaitlist).where(
                RecitalWaitlist.recital_id == recital_id,
                RecitalWaitlist.status.in_(["waiting", "notified"]),
            )
        ).scalar_one()

        capacity_info = {
            "recital_id": str(recital.id),
            "capacity": recital.capacity,
            "confirmed_participants": confirmed_count,
            "waitlist_count": waitlist_count,
            "available_spots": recital.capacity - confirmed_count if recital.capacity else None,
            "is_full": recital.capacity and confirmed_count >= recital.capacity,
            "has_waitlist": waitlist_count > 0,
        }

        return capacity_info

    def process_waitlist_for_capacity(self, recital_id: UUID, spots_available: int) -> list[RecitalParticipant]:
        """Process waitlist entries when capacity becomes available."""
        if spots_available <= 0:
            return []

        # Get waitlist entries ordered by priority
        waitlist_entries = self.session.execute(
            select(RecitalWaitlist).where(
                RecitalWaitlist.recital_id == recital_id,
                RecitalWaitlist.status.in_(["waiting", "notified"]),
            ).order_by(RecitalWaitlist.priority.desc(), RecitalWaitlist.requested_at.asc())
        ).scalars().all()

        converted_participants = []
        converted_count = 0

        for entry in waitlist_entries:
            if converted_count >= spots_available:
                break

            try:
                participant = self.convert_waitlist_to_participant(entry.id, None)  # No specific converter
                converted_participants.append(participant)
                converted_count += 1
            except ValidationError:
                # Skip this entry if conversion fails
                continue

        return converted_participants

    # ===== NOTIFICATION METHODS =====

    def _check_capacity_notifications(self, recital: Recital) -> None:
        """Check if capacity-related notifications need to be sent."""
        try:
            capacity_info = self.get_recital_capacity_info(recital.id)

            # Notify when recital becomes full
            if capacity_info["is_full"] and capacity_info["waitlist_count"] > 0:
                self._notify_recital_full(recital)

            # Notify when capacity opens up
            elif not capacity_info["is_full"] and capacity_info["waitlist_count"] > 0:
                # Process waitlist automatically if configured
                available_spots = capacity_info["available_spots"] or 0
                if available_spots > 0:
                    converted = self.process_waitlist_for_capacity(recital.id, available_spots)
                    if converted:
                        self._notify_capacity_opened(recital, converted)

        except Exception as e:
            # Log error but don't fail the main operation
            print(f"Failed to check capacity notifications: {e}")

    def _calculate_waitlist_priority(self, student_id: UUID) -> int:
        """Calculate priority for a student on the waitlist."""
        # Simple priority calculation based on registration history
        # Higher priority for students with more recital participations
        participation_count = self.session.execute(
            select(func.count()).select_from(RecitalParticipant).where(
                RecitalParticipant.student_id == student_id,
                RecitalParticipant.confirmation_status == "confirmed",
            )
        ).scalar_one()

        # Base priority + bonus for participation history
        return 50 + (participation_count * 10)

    # ===== NOTIFICATION HELPER METHODS =====

    def _notify_waitlist_addition(self, waitlist_entry: RecitalWaitlist) -> None:
        """Send notification when student is added to waitlist."""
        try:
            from solmaior_backend.services.communication import NotificationService
            from solmaior_backend.api.schemas.communication import NotificationCreate, NotificationChannel, NotificationType

            student = self.session.get(Student, waitlist_entry.student_id)
            recital = self.get_recital(waitlist_entry.recital_id)

            if not student or not student.email:
                return

            notification_data = NotificationCreate(
                recipient_id=student.user_id,
                recipient_type="student",
                notification_type=NotificationType.INFO,
                title="Adicionado à Lista de Espera",
                content=f"Você foi adicionado à lista de espera para o recital '{recital.title}' em {recital.date.strftime('%d/%m/%Y')}. Entraremos em contato assim que uma vaga for liberada.",
                channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                scheduled_at=None,
                metadata={
                    "waitlist_entry_id": str(waitlist_entry.id),
                    "recital_id": str(recital.id),
                    "student_id": str(student.id),
                }
            )

            notification_service = NotificationService(self.session)
            notification_service.create_notification(notification_data, recital.school_id)

        except Exception as e:
            print(f"Failed to send waitlist addition notification: {e}")

    def _notify_waitlist_conversion(self, waitlist_entry: RecitalWaitlist, participant: RecitalParticipant) -> None:
        """Send notification when waitlist entry is converted to participant."""
        try:
            from solmaior_backend.services.communication import NotificationService
            from solmaior_backend.api.schemas.communication import NotificationCreate, NotificationChannel, NotificationType

            student = self.session.get(Student, waitlist_entry.student_id)
            recital = self.get_recital(waitlist_entry.recital_id)

            if not student or not student.email:
                return

            notification_data = NotificationCreate(
                recipient_id=student.user_id,
                recipient_type="student",
                notification_type=NotificationType.SUCCESS,
                title="Vaga Liberada no Recital!",
                content=f"Uma vaga foi liberada para você no recital '{recital.title}' em {recital.date.strftime('%d/%m/%Y')}. Sua participação foi confirmada automaticamente.",
                channels=[NotificationChannel.EMAIL, NotificationChannel.IN_APP],
                scheduled_at=None,
                metadata={
                    "waitlist_entry_id": str(waitlist_entry.id),
                    "participant_id": str(participant.id),
                    "recital_id": str(recital.id),
                    "student_id": str(student.id),
                }
            )

            notification_service = NotificationService(self.session)
            notification_service.create_notification(notification_data, recital.school_id)

        except Exception as e:
            print(f"Failed to send waitlist conversion notification: {e}")

    def _notify_recital_full(self, recital: Recital) -> None:
        """Send notification when recital reaches full capacity."""
        # This could notify administrators or send general announcements
        pass

    def _notify_capacity_opened(self, recital: Recital, converted_participants: list[RecitalParticipant]) -> None:
        """Send notification when capacity opens and participants are converted."""
        # This could notify administrators about automatic conversions
        pass
