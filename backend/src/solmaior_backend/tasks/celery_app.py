"""Celery application factory for SolMaior."""

from __future__ import annotations

from typing import Any, Dict

from celery import Celery
from celery.schedules import crontab
from celery.signals import task_postrun, task_prerun
from kombu import Exchange, Queue

from solmaior_backend.config import Settings, get_settings
from solmaior_backend.observability.metrics import (
    record_celery_task_end,
    record_celery_task_start,
)

celery_app = Celery("solmaior_backend")


def init_celery(flask_app) -> Celery:
    """Bind Celery with the current Flask app context and settings."""
    settings = get_settings()

    celery_app.conf.update(_create_celery_config(settings))
    celery_app.conf.beat_schedule = _create_beat_schedule(settings)
    celery_app.conf.task_queues = _create_task_queues(settings)

    class FlaskContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            with flask_app.app_context():
                return super().__call__(*args, **kwargs)

    celery_app.Task = FlaskContextTask

    _register_signals()

    return celery_app


def _create_celery_config(settings: Settings) -> Dict[str, Any]:
    return {
        "broker_url": settings.celery_broker,
        "result_backend": settings.celery_backend,
        "timezone": settings.celery_timezone,
        "enable_utc": settings.celery_enable_utc,
        "task_serializer": settings.celery_task_serializer,
        "result_serializer": "json",
        "accept_content": settings.celery_accept_content_list,
        "task_default_queue": settings.celery_task_default_queue,
        "worker_max_tasks_per_child": settings.celery_worker_max_tasks_per_child,
        "broker_transport_options": {"visibility_timeout": settings.celery_visibility_timeout},
        "task_track_started": True,
        "beat_max_loop_interval": settings.celery_beat_heartbeat_interval,
    }


def _create_beat_schedule(settings: Settings) -> Dict[str, Any]:
    return {
        "asaas-hourly-status-check": {
            "task": "solmaior_backend.tasks.payments.asaas_hourly_reconciliation",
            "schedule": crontab(*settings.celery_beat_asaas_reconciliation_cron.split()),
            "options": {"queue": "payments"},
        },
        "celery-worker-heartbeat": {
            "task": "solmaior_backend.tasks.monitoring.worker_heartbeat",
            "schedule": settings.celery_beat_heartbeat_interval,
            "options": {"queue": "monitoring"},
        },
        "nightly-financial-projection": {
            "task": "solmaior_backend.tasks.payments.recalculate_financial_projection",
            "schedule": crontab(minute="0", hour="3"),
            "options": {"queue": "analytics"},
        },
        "daily-waitlist-priority-update": {
            "task": "solmaior_backend.tasks.waitlist.update_waitlist_priorities",
            "schedule": crontab(minute="0", hour="2"),  # Daily at 2 AM
            "options": {"queue": "default"},
        },
        "weekly-waitlist-expiry-check": {
            "task": "solmaior_backend.tasks.waitlist.expire_old_waitlist_entries",
            "schedule": crontab(minute="0", hour="1", day_of_week="1"),  # Weekly on Monday at 1 AM
            "options": {"queue": "default"},
        },
    }


def _create_task_queues(settings: Settings) -> tuple[Queue, ...]:
    default_exchange = Exchange(settings.celery_task_default_queue, type="direct")
    payments_exchange = Exchange("payments", type="direct")
    monitoring_exchange = Exchange("monitoring", type="direct")
    analytics_exchange = Exchange("analytics", type="direct")

    return (
        Queue(settings.celery_task_default_queue, default_exchange, routing_key=settings.celery_task_default_queue),
        Queue("payments", payments_exchange, routing_key="payments"),
        Queue("monitoring", monitoring_exchange, routing_key="monitoring"),
        Queue("analytics", analytics_exchange, routing_key="analytics"),
    )


def _register_signals() -> None:
    @task_prerun.connect
    def _on_task_prerun(task_id, task, *args, **kwargs):  # pragma: no cover - signal wiring
        record_celery_task_start(task.name)

    @task_postrun.connect
    def _on_task_postrun(task_id, task, retval, state, **kwargs):  # pragma: no cover - signal wiring
        record_celery_task_end(task.name, state)


__all__ = ["celery_app", "init_celery"]
