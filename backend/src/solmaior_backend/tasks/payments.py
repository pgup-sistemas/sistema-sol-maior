"""Payment-related Celery tasks aligned with SolMaior SPEC."""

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
    from solmaior_backend.services.payment_reconciliation import PaymentsReconciliationService  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    PaymentsReconciliationService = None  # type: ignore

try:  # pragma: no cover - optional dependency shim
    from solmaior_backend.services.analytics.financial_projection import FinancialProjectionService  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    FinancialProjectionService = None  # type: ignore

logger = get_task_logger(__name__)
log = structlog.get_logger(__name__) if structlog is not None else logger


def _get_reconciliation_service() -> PaymentsReconciliationService:
    if PaymentsReconciliationService is None:  # pragma: no cover - test fallback
        return _StubReconciliationService()
    return PaymentsReconciliationService()


def _get_projection_service() -> FinancialProjectionService:
    if FinancialProjectionService is None:  # pragma: no cover - test fallback
        return _StubFinancialProjectionService()
    return FinancialProjectionService()


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.payments.asaas_hourly_reconciliation",
    queue="payments",
    soft_time_limit=300,
    time_limit=600,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_kwargs={"max_retries": 3},
)
def asaas_hourly_reconciliation(self) -> dict[str, str]:
    """Fetch Asaas payment updates hourly with circuit breaker semantics."""
    service = _get_reconciliation_service()
    task_name = "solmaior_backend.tasks.payments.asaas_hourly_reconciliation"
    record_celery_task_start(task_name)
    try:
        result = service.reconcile_pending_payments()
    except Exception:  # pragma: no cover - celery will handle retries
        record_celery_task_end(task_name, "FAILURE")
        raise
    record_celery_task_end(task_name, "SUCCESS")

    log.info("payments.asaas.reconciliation.completed", **result)
    logger.info("Asaas reconciliation executed", extra=result)
    return result


@celery_app.task(
    bind=True,
    name="solmaior_backend.tasks.payments.recalculate_financial_projection",
    queue="analytics",
    soft_time_limit=900,
    time_limit=1200,
)
def recalculate_financial_projection(self) -> dict[str, str]:
    """Nightly financial projection recalculation for renewals and revenue forecasting."""
    service = _get_projection_service()
    result = service.recalculate()

    log.info("analytics.financial_projection.recalculated", **result)
    logger.info("Financial projection recalculated", extra=result)
    return result


class _StubReconciliationService:  # pragma: no cover - fallback for optional module
    def reconcile_pending_payments(self) -> dict[str, Any]:
        logger.warning(
            "PaymentsReconciliationService não disponível; tarefa executada em modo stub",
        )
        return {"status": "stub", "processed": 0}


class _StubFinancialProjectionService:  # pragma: no cover - fallback for optional module
    def recalculate(self) -> dict[str, Any]:
        logger.warning(
            "FinancialProjectionService não disponível; cálculo executado em modo stub",
        )
        return {"status": "stub", "updated": False}
