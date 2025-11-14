"""Prometheus metrics definitions and helpers - FIXED VERSION"""

from __future__ import annotations

from typing import Optional

try:  # pragma: no cover - optional dependency shim
    from prometheus_client import Counter, Gauge, Histogram  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class _NoOpValue:
        def get(self):
            return 0

    class _NoOpMetric:  # type: ignore
        def __init__(self, *_, **__):
            self._value = _NoOpValue()

        def labels(self, *_, **__):
            return self

        def inc(self, *_args, **__kwargs):
            return None

        def observe(self, *_args, **__kwargs):
            return None

        def dec(self, *_args, **__kwargs):
            return None

        def set(self, *_args, **__kwargs):
            return None

    Counter = Gauge = Histogram = _NoOpMetric  # type: ignore

# Metrics with proper label names
REQUEST_COUNT = Counter("request_total", "Total HTTP requests", labelnames=("method", "endpoint", "status"))
REQUEST_DURATION = Histogram("request_duration_seconds", "HTTP request duration in seconds", labelnames=("endpoint",))
ERROR_COUNT = Counter("request_errors_total", "Total HTTP errors", labelnames=("endpoint", "status"))
ACTIVE_SCHOOL_REQUEST = Gauge("active_school_request", "Number of in-flight HTTP requests", labelnames=("school_id",))
CELERY_TASK_STARTED = Counter("celery_task_started_total", "Total Celery tasks started", labelnames=("task_name",))
CELERY_TASK_COMPLETED = Counter("celery_task_completed_total", "Total Celery tasks completed successfully", labelnames=("task_name",))
CELERY_TASK_FAILED = Counter("celery_task_failed_total", "Total Celery tasks failed", labelnames=("task_name",))
CELERY_TASK_ACTIVE = Gauge("celery_tasks_in_progress", "Number of Celery tasks currently running", labelnames=("task_name",))
PAYMENT_RECONCILIATION_COUNTER = Counter("payment_reconciliation_total", "Total reconciled payments", labelnames=("gateway", "result"))
PAYMENT_RECONCILIATION_SUMMARY = Gauge("payment_reconciliation_summary", "Summary of reconciliation batch processing", labelnames=("metric",))


def observe_request(method: str, endpoint: str, status_code: int, duration: float, school_id: Optional[str]) -> None:
    REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=str(status_code)).inc()
    REQUEST_DURATION.labels(endpoint=endpoint).observe(duration)

    if status_code >= 500:
        ERROR_COUNT.labels(endpoint=endpoint, status=str(status_code)).inc()


def record_school_request_start(school_id: Optional[str]) -> None:
    if school_id:
        ACTIVE_SCHOOL_REQUEST.labels(school_id=school_id).inc()


def record_school_request_end(school_id: Optional[str]) -> None:
    if school_id:
        gauge = ACTIVE_SCHOOL_REQUEST.labels(school_id=school_id)
        gauge.dec()


def record_celery_task_start(task_name: str) -> None:
    CELERY_TASK_STARTED.labels(task_name=task_name).inc()
    CELERY_TASK_ACTIVE.labels(task_name=task_name).inc()


def record_celery_task_end(task_name: str, state: str) -> None:
    gauge = CELERY_TASK_ACTIVE.labels(task_name=task_name)
    gauge.dec()
    if gauge._value.get() < 0:  # type: ignore[attr-defined]
        gauge.set(0)

    if state.upper() == "SUCCESS":
        CELERY_TASK_COMPLETED.labels(task_name=task_name).inc()
    else:
        CELERY_TASK_FAILED.labels(task_name=task_name).inc()


def record_payment_reconciliation(gateway: str, result: str) -> None:
    PAYMENT_RECONCILIATION_COUNTER.labels(gateway=gateway, result=result).inc()


def record_payment_reconciliation_summary(
    *, total_candidates: int, processed: int, skipped: int
) -> None:
    PAYMENT_RECONCILIATION_SUMMARY.labels(metric="total_candidates").set(total_candidates)
    PAYMENT_RECONCILIATION_SUMMARY.labels(metric="processed").set(processed)
    PAYMENT_RECONCILIATION_SUMMARY.labels(metric="skipped").set(skipped)
