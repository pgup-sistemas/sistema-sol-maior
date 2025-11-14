from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from solmaior_backend.db.models.core import User
from solmaior_backend.db.models.extended import Notification
from solmaior_backend.db.models.core import User
from solmaior_backend.utils.email import EmailMessage, send_email


@dataclass
class NotificationData:
    """Data structure for notification content."""
    title: str
    message: str
    type: str = "info"  # info, warning, success, error, reminder
    category: str = "system"  # lesson, payment, ticket, homework, feedback, recital, system, renewal, waitlist
    action_url: Optional[str] = None
    action_label: Optional[str] = None
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    expires_at: Optional[datetime] = None


class NotificationService:
    """Service for handling notifications across multiple channels."""

    def __init__(self, db: Session):
        self.db = db

    def create_notification(
        self,
        user_id: str,
        school_id: str,
        notification_data: NotificationData,
        priority: str = "medium"
    ) -> Notification:
        """Create an in-app notification."""
        notification = Notification(
            school_id=school_id,
            user_id=user_id,
            title=notification_data.title,
            message=notification_data.message,
            type=notification_data.type,
            category=notification_data.category,
            priority=priority,
            action_url=notification_data.action_url,
            action_label=notification_data.action_label,
            related_entity_type=notification_data.related_entity_type,
            related_entity_id=notification_data.related_entity_id,
            expires_at=notification_data.expires_at
        )

        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)

        return notification

    def send_notification(
        self,
        user_id: str,
        school_id: str,
        notification_data: NotificationData,
        channels: List[str] = None,
        priority: str = "medium"
    ) -> Dict[str, bool]:
        """Send notification through multiple channels."""
        if channels is None:
            channels = ["in_app"]

        results = {}

        # Get user preferences
        user_prefs = self.get_user_preferences(user_id)

        # Create in-app notification
        if "in_app" in channels:
            notification = self.create_notification(user_id, school_id, notification_data, priority)
            results["in_app"] = True

        # Send email if enabled
        if "email" in channels and user_prefs.get("email_enabled", True):
            results["email"] = self._send_email_notification(user_id, notification_data)

        # Send SMS if enabled (future implementation)
        if "sms" in channels and user_prefs.get("sms_enabled", False):
            results["sms"] = self._send_sms_notification(user_id, notification_data)

        return results

    def get_user_notifications(
        self,
        user_id: str,
        limit: int = 50,
        unread_only: bool = False
    ) -> List[Notification]:
        """Get user notifications."""
        query = select(Notification).where(
            Notification.user_id == user_id
        ).order_by(Notification.created_at.desc())

        if unread_only:
            query = query.where(Notification.read == False)

        query = query.limit(limit)

        return self.db.execute(query).scalars().all()

    def mark_notification_read(self, notification_id: str, user_id: str) -> bool:
        """Mark a notification as read."""
        notification = self.db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id
            )
        ).scalar_one_or_none()

        if notification:
            notification.read = True
            notification.read_at = datetime.utcnow()
            self.db.commit()
            return True

        return False

    def mark_all_notifications_read(self, user_id: str) -> int:
        """Mark all user notifications as read."""
        notifications = self.db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.read == False
            )
        ).scalars().all()

        for notification in notifications:
            notification.read = True
            notification.read_at = datetime.utcnow()

        self.db.commit()
        return len(notifications)

    def get_unread_count(self, user_id: str) -> int:
        """Get count of unread notifications."""
        result = self.db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.read == False
            )
        ).scalars().all()

        return len(result)

    def get_user_preferences(self, user_id: str) -> Dict:
        """Get user notification preferences."""
        prefs = self.db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id
            )
        ).scalar_one_or_none()

        if not prefs:
            # Return default preferences
            return {
                "email_enabled": True,
                "sms_enabled": False,
                "push_enabled": True,
                "lesson_reminders": True,
                "payment_reminders": True,
                "reschedule_notifications": True,
                "feedback_notifications": True,
                "homework_notifications": True,
                "recital_notifications": True,
                "marketing_emails": False,
                "reminder_hours_before": 24
            }

        return {
            "email_enabled": prefs.email_enabled,
            "sms_enabled": prefs.sms_enabled,
            "push_enabled": prefs.push_enabled,
            "lesson_reminders": prefs.lesson_reminders,
            "payment_reminders": prefs.payment_reminders,
            "reschedule_notifications": prefs.reschedule_notifications,
            "feedback_notifications": prefs.feedback_notifications,
            "homework_notifications": prefs.homework_notifications,
            "recital_notifications": prefs.recital_notifications,
            "marketing_emails": prefs.marketing_emails,
            "reminder_hours_before": prefs.reminder_hours_before
        }

    def update_user_preferences(self, user_id: str, preferences: Dict) -> bool:
        """Update user notification preferences."""
        prefs = self.db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id
            )
        ).scalar_one_or_none()

        if not prefs:
            prefs = NotificationPreference(user_id=user_id)
            self.db.add(prefs)

        for key, value in preferences.items():
            if hasattr(prefs, key):
                setattr(prefs, key, value)

        self.db.commit()
        return True

    def _send_email_notification(self, user_id: str, notification_data: NotificationData) -> bool:
        """Send email notification."""
        try:
            # Get user email
            user = self.db.execute(
                select(User).where(User.id == user_id)
            ).scalar_one_or_none()

            if not user or not user.email:
                return False

            # Create email message
            email_message = EmailMessage(
                subject=f"SolMaior - {notification_data.title}",
                sender="noreply@solmaior.com",
                recipients=[user.email],
                body=notification_data.message,
                html=self._generate_html_email(notification_data)
            )

            send_email(email_message)
            return True

        except Exception as e:
            # Log error but don't fail the notification
            print(f"Error sending email notification: {e}")
            return False

    def _send_sms_notification(self, user_id: str, notification_data: NotificationData) -> bool:
        """Send SMS notification (placeholder for future implementation)."""
        # TODO: Implement SMS sending with Twilio or similar
        print(f"SMS notification to {user_id}: {notification_data.title}")
        return False

    def _generate_html_email(self, notification_data: NotificationData) -> str:
        """Generate HTML email content."""
        action_button = ""
        if notification_data.action_url and notification_data.action_label:
            action_button = f"""
            <div style="margin: 20px 0;">
                <a href="{notification_data.action_url}"
                   style="background-color: #3B82F6; color: white; padding: 12px 24px;
                          text-decoration: none; border-radius: 6px; display: inline-block;">
                    {notification_data.action_label}
                </a>
            </div>
            """

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>SolMaior - {notification_data.title}</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                    <h1 style="color: #1f2937; margin: 0 0 10px 0;">{notification_data.title}</h1>
                    <p style="margin: 0; color: #6b7280;">SolMaior - Sistema de Gestão Escolar</p>
                </div>

                <div style="background-color: white; padding: 20px; border-radius: 8px; border: 1px solid #e5e7eb;">
                    <p style="margin: 0 0 20px 0;">{notification_data.message}</p>
                    {action_button}
                </div>

                <div style="margin-top: 20px; padding-top: 20px; border-top: 1px solid #e5e7eb; color: #6b7280; font-size: 14px;">
                    <p>Esta é uma mensagem automática do sistema SolMaior.</p>
                    <p>Se você não deseja receber estas notificações, pode alterar suas preferências em seu perfil.</p>
                </div>
            </div>
        </body>
        </html>
        """

    # Specific notification methods
    def send_lesson_reminder(self, user_id: str, school_id: str, lesson_data: Dict) -> Dict[str, bool]:
        """Send lesson reminder notification."""
        title = f"Lembrete: Aula de {lesson_data.get('course_name', 'Música')}"
        message = f"Sua aula está agendada para amanhã às {lesson_data.get('start_time', '')}. Não se esqueça de comparecer!"

        notification_data = NotificationData(
            title=title,
            message=message,
            type="reminder",
            category="lesson",
            action_url=f"/portal/lessons",
            action_label="Ver Detalhes da Aula"
        )

        return self.send_notification(user_id, school_id, notification_data, ["in_app", "email"])

    def send_payment_reminder(self, user_id: str, school_id: str, payment_data: Dict) -> Dict[str, bool]:
        """Send payment reminder notification."""
        title = "Lembrete de Pagamento"
        message = f"Você tem um pagamento pendente no valor de R$ {payment_data.get('amount', '0.00')} com vencimento em {payment_data.get('due_date', 'data não informada')}."

        notification_data = NotificationData(
            title=title,
            message=message,
            type="warning",
            category="payment",
            action_url=f"/portal/payments",
            action_label="Ver Pagamentos"
        )

        return self.send_notification(user_id, school_id, notification_data, ["in_app", "email"])

    def send_feedback_notification(self, user_id: str, school_id: str, feedback_data: Dict) -> Dict[str, bool]:
        """Send feedback notification."""
        title = "Novo Feedback Recebido"
        message = f"Você recebeu feedback de {feedback_data.get('teacher_name', 'seu professor')} sobre sua aula."

        notification_data = NotificationData(
            title=title,
            message=message,
            type="success",
            category="feedback",
            action_url=f"/portal/feedback",
            action_label="Ver Feedback"
        )

        return self.send_notification(user_id, school_id, notification_data, ["in_app", "email"])

    def send_homework_notification(self, user_id: str, school_id: str, homework_data: Dict) -> Dict[str, bool]:
        """Send homework notification."""
        title = "Nova Tarefa de Casa"
        message = f"Uma nova tarefa foi atribuída: {homework_data.get('title', '')}. Prazo: {homework_data.get('due_date', 'data não informada')}."

        notification_data = NotificationData(
            title=title,
            message=message,
            type="info",
            category="homework",
            action_url=f"/portal/materials",
            action_label="Ver Tarefa"
        )

        return self.send_notification(user_id, school_id, notification_data, ["in_app", "email"])

    def send_recital_notification(self, user_id: str, school_id: str, recital_data: Dict) -> Dict[str, bool]:
        """Send recital notification."""
        title = f"Recital: {recital_data.get('title', 'Apresentação Musical')}"
        message = f"Você está inscrito no recital que acontecerá em {recital_data.get('date', 'data não informada')}."

        notification_data = NotificationData(
            title=title,
            message=message,
            type="info",
            category="recital",
            action_url=f"/portal/calendar",
            action_label="Ver no Calendário"
        )

        return self.send_notification(user_id, school_id, notification_data, ["in_app", "email"])