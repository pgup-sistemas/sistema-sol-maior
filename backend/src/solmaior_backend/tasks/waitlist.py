"""Waitlist-related Celery tasks for priority management."""

from __future__ import annotations

from typing import Any

from celery.utils.log import get_task_logger

from solmaior_backend.observability.metrics import (
    record_celery_task_end,
    record_celery_task_start,
)
from solmaior_backend.tasks.celery_app import celery_app

try:  # pragma: no cover - optional dependency shim
    import structlog  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    structlog = None  # type: ignore

try:  # pragma: no cover - optional dependency shim
    from solmaior_backend.services.waitlist_service import WaitlistService  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    WaitlistService = None  # type: ignore

logger = get_task_logger(__name__)
log = structlog.get_logger(__name__) if structlog is not None else logger


def _get_waitlist_service() -> WaitlistService:
    if WaitlistService is None:  # pragma: no cover - test fallback
        return _StubWaitlistService()
    return WaitlistService()


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.waitlist.update_priorities",
    queue="default",
    soft_time_limit=300,
    time_limit=600,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_kwargs={"max_retries": 3},
)
def update_waitlist_priorities(self) -> dict[str, Any]:
    """Update dynamic priorities for all active waitlist entries."""
    service = _get_waitlist_service()
    task_name = "solmaior_backend.tasks.waitlist.update_priorities"
    record_celery_task_start(task_name)

    try:
        updated_entries = service.update_priorities_batch()
        result = {
            "status": "success",
            "updated_entries": len(updated_entries),
            "entry_ids": [str(entry.id) for entry in updated_entries]
        }
    except Exception:  # pragma: no cover - celery will handle retries
        record_celery_task_end(task_name, "FAILURE")
        raise

    record_celery_task_end(task_name, "SUCCESS")

    log.info("waitlist.priorities.updated", **result)
    logger.info("Waitlist priorities updated", extra=result)
    return result


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.waitlist.expire_old_entries",
    queue="default",
    soft_time_limit=300,
    time_limit=600,
)
def expire_old_waitlist_entries(self) -> dict[str, Any]:
    """Expire waitlist entries that are older than 90 days."""
    service = _get_waitlist_service()
    expired_entries = service.expire_old_entries()

    result = {
        "status": "success",
        "expired_entries": len(expired_entries),
        "entry_ids": [str(entry.id) for entry in expired_entries]
    }

    log.info("waitlist.entries.expired", **result)
    logger.info("Old waitlist entries expired", extra=result)
    return result


class _StubWaitlistService:  # pragma: no cover - fallback for optional module
    def update_priorities_batch(self) -> list:
        logger.warning(
            "WaitlistService não disponível; tarefa executada em modo stub",
        )
        return []

    def expire_old_entries(self) -> list:
        logger.warning(
            "WaitlistService não disponível; tarefa executada em modo stub",
        )
        return []