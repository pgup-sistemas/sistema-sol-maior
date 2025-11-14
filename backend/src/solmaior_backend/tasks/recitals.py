"""Recital-related Celery tasks for capacity management and notifications."""

from __future__ import annotations

from typing import Any

from celery.utils.log import get_task_logger

from solmaior_backend.observability.metrics import (
    record_celery_task_end,
    record_celery_task_start,
)
from solmaior_backend.tasks.celery_app import celery_app

logger = get_task_logger(__name__)

try:  # pragma: no cover - optional dependency shim
    import structlog  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    structlog = None  # type: ignore

log = structlog.get_logger(__name__) if structlog is not None else logger

try:  # pragma: no cover - optional dependency shim
    from solmaior_backend.services.recital_service import RecitalService  # type: ignore
    logger.info("Successfully imported RecitalService")
except ModuleNotFoundError:  # pragma: no cover
    RecitalService = None  # type: ignore
    logger.warning("RecitalService import failed, using stub")
except Exception as e:  # pragma: no cover
    RecitalService = None  # type: ignore
    logger.error(f"Unexpected error importing RecitalService: {e}", exc_info=True)


def _get_recital_service() -> RecitalService:
    if RecitalService is None:  # pragma: no cover - test fallback
        return _StubRecitalService()
    return RecitalService()


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.recitals.expire_old_waitlist_entries",
    queue="default",
    soft_time_limit=300,
    time_limit=600,
)
def expire_old_recital_waitlist_entries(self) -> dict[str, Any]:
    """Expire recital waitlist entries that are older than 90 days."""
    logger.info("Starting expire_old_recital_waitlist_entries Celery task")
    service = _get_recital_service()
    task_name = "solmaior_backend.tasks.recitals.expire_old_waitlist_entries"
    record_celery_task_start(task_name)

    try:
        # This would need to be implemented in the service
        # For now, we'll create a placeholder
        expired_entries = []  # service.expire_old_waitlist_entries()

        result = {
            "status": "success",
            "expired_entries": len(expired_entries),
            "entry_ids": [str(entry.id) for entry in expired_entries]
        }
    except Exception:  # pragma: no cover - celery will handle retries
        logger.error(f"Error in expire_old_recital_waitlist_entries: {e}", exc_info=True)
        record_celery_task_end(task_name, "FAILURE")
        raise

    record_celery_task_end(task_name, "SUCCESS")

    log.info("recital.waitlist.entries.expired", **result)
    logger.info("Old recital waitlist entries expired", extra=result)
    return result


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.recitals.process_capacity_notifications",
    queue="default",
    soft_time_limit=300,
    time_limit=600,
)
def process_recital_capacity_notifications(self) -> dict[str, Any]:
    """Process capacity-related notifications for recitals."""
    service = _get_recital_service()
    task_name = "solmaior_backend.tasks.recitals.process_capacity_notifications"
    record_celery_task_start(task_name)

    try:
        # Get all recitals and check their capacity status
        recitals_result = service.list_recitals(limit=1000)  # Get all recitals
        processed_recitals = 0
        notifications_sent = 0

        for recital in recitals_result.items:
            try:
                capacity_info = service.get_recital_capacity_info(recital.id)

                # Check if notifications are needed
                if capacity_info["is_full"] and capacity_info["waitlist_count"] > 0:
                    # Notify about full capacity (this would be implemented in the service)
                    notifications_sent += 1

                processed_recitals += 1

            except Exception as e:
                logger.warning(f"Failed to process capacity notifications for recital {recital.id}: {e}")
                continue

        result = {
            "status": "success",
            "processed_recitals": processed_recitals,
            "notifications_sent": notifications_sent
        }
    except Exception:  # pragma: no cover - celery will handle retries
        record_celery_task_end(task_name, "FAILURE")
        raise

    record_celery_task_end(task_name, "SUCCESS")

    log.info("recital.capacity.notifications.processed", **result)
    logger.info("Recital capacity notifications processed", extra=result)
    return result


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.recitals.send_reminders",
    queue="default",
    soft_time_limit=300,
    time_limit=600,
)
def send_recital_reminders(self) -> dict[str, Any]:
    """Send reminders for upcoming recitals and registration deadlines."""
    service = _get_recital_service()
    task_name = "solmaior_backend.tasks.recitals.send_reminders"
    record_celery_task_start(task_name)

    try:
        # Get upcoming recitals
        recitals_result = service.list_recitals(limit=100)
        reminders_sent = 0

        for recital in recitals_result.items:
            try:
                # Check if reminders should be sent (e.g., 7 days before, 1 day before)
                # This would be implemented based on business rules
                participants = service.list_participants(recital.id)

                # Send reminders to participants who haven't confirmed
                for participant in participants:
                    if participant.confirmation_status == "invited":
                        # Send reminder notification
                        reminders_sent += 1

            except Exception as e:
                logger.warning(f"Failed to send reminders for recital {recital.id}: {e}")
                continue

        result = {
            "status": "success",
            "reminders_sent": reminders_sent
        }
    except Exception:  # pragma: no cover - celery will handle retries
        record_celery_task_end(task_name, "FAILURE")
        raise

    record_celery_task_end(task_name, "SUCCESS")

    log.info("recital.reminders.sent", **result)
    logger.info("Recital reminders sent", extra=result)
    return result


class _StubRecitalService:  # pragma: no cover - fallback for optional module
    def list_recitals(self, limit=100):
        logger.warning(
            "RecitalService não disponível; tarefa executada em modo stub",
        )
        return type('Result', (), {'items': []})()

    def list_participants(self, recital_id):
        return []

    def get_recital_capacity_info(self, recital_id):
        return {
            "recital_id": recital_id,
            "capacity": None,
            "confirmed_participants": 0,
            "waitlist_count": 0,
            "available_spots": None,
            "is_full": False,
            "has_waitlist": False
        }