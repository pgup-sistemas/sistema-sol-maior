"""Monitoring-related Celery tasks."""

from __future__ import annotations

import socket
import structlog
from celery.utils.log import get_task_logger

from solmaior_backend.tasks.celery_app import celery_app
logger = get_task_logger(__name__)
log = structlog.get_logger(__name__)


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.monitoring.worker_heartbeat",
    queue="monitoring",
    soft_time_limit=30,
    time_limit=60,
)
def worker_heartbeat(self) -> dict[str, str]:
    """Periodic heartbeat to confirm worker availability."""
    hostname = socket.gethostname()
    payload = {
        "worker": hostname,
        "task_id": self.request.id,
        "queue": self.request.delivery_info.get("routing_key", "unknown"),
    }

    log.info("celery.worker.heartbeat", **payload)
    logger.info("Celery heartbeat", extra=payload)
    return payload
