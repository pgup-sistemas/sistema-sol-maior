"""REST endpoints for payment management."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.payments import (
    PaymentCreate,
    PaymentListResponse,
    PaymentResponse,
    PaymentUpdate,
    PaymentSearchRequest,
)
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.payments import PaymentService
from solmaior_backend.services.payment_reconciliation import PaymentsReconciliationService

payments_bp = Blueprint("payments", __name__, url_prefix="/payments")


def _service() -> PaymentService:
    return PaymentService()


def _reconciliation_service() -> PaymentsReconciliationService:
    return PaymentsReconciliationService()


def _handle_validation(error: ValidationError):
    return jsonify({"detail": str(error)}), 400


def _handle_not_found(error: NotFoundError):
    return jsonify({"detail": str(error)}), 404


def _filters_payload() -> dict:
    status_list = request.args.getlist("status") or None
    payload: dict[str, object | None] = {
        "status": status_list,
        "student_id": request.args.get("student_id"),
        "contract_id": request.args.get("contract_id"),
        "subscription_id": request.args.get("subscription_id"),
        "course_id": request.args.get("course_id"),
        "due_date_from": request.args.get("due_date_from"),
        "due_date_to": request.args.get("due_date_to"),
        "payment_method": request.args.get("payment_method"),
        "gateway": request.args.get("gateway"),
    }
    return payload


@payments_bp.get("/")
def list_payments():
    service = _service()
    try:
        schema = PaymentListFilters.model_validate(_filters_payload())
        filters = schema.model_dump(exclude_none=True)
        records = service.list_payments(**filters)
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentListResponse(
        items=[PaymentResponse.model_validate(record) for record in records]
    )
    return jsonify(response.model_dump(mode="json"))


@payments_bp.post("/")
def create_payment():
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = PaymentCreate.model_validate(payload)
        record = service.create_payment(schema.model_dump())
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json")), 201


@payments_bp.get("/<uuid:payment_id>")
def get_payment(payment_id: UUID):
    service = _service()

    try:
        record = service.get_payment(payment_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = PaymentResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@payments_bp.put("/<uuid:payment_id>")
def update_payment(payment_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = PaymentUpdate.model_validate(payload)
        record = service.update_payment(payment_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@payments_bp.post("/<uuid:payment_id>/process")
def process_payment(payment_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = PaymentProcessRequest.model_validate(payload)
        record = service.process_payment(payment_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@payments_bp.post("/<uuid:payment_id>/refund")
def refund_payment(payment_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = PaymentRefundRequest.model_validate(payload)
        record = service.refund_payment(payment_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@payments_bp.post("/bulk-generate")
def bulk_generate_payments():
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = PaymentBulkGenerateRequest.model_validate(payload)
        records = service.bulk_generate(schema.model_dump())
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentListResponse(
        items=[PaymentResponse.model_validate(record) for record in records]
    )
    return jsonify(response.model_dump(mode="json")), 201


@payments_bp.get("/overdue")
def list_overdue_payments():
    service = _service()

    try:
        records, total, count = service.list_overdue_payments()
    except ValidationError as error:
        return _handle_validation(error)

    response = PaymentOverdueListResponse(
        items=[PaymentResponse.model_validate(record) for record in records],
        total_overdue_amount=total,
        count=count,
    )
    return jsonify(response.model_dump(mode="json"))


@payments_bp.post("/reconcile")
def reconcile_payments():
    """Manual payment reconciliation endpoint with audit logging."""
    service = _reconciliation_service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = PaymentReconciliationRequest.model_validate(payload)
        
        # Log the reconciliation attempt for audit
        try:
            from solmaior_backend.logging.config import structlog
            logger = structlog.get_logger("payments.reconciliation")
        except ImportError:
            import logging
            logger = logging.getLogger("payments.reconciliation")
            
        logger.info(
            "payments.reconciliation.manual_started",
            dry_run=schema.dry_run,
            gateway_filter=schema.gateway_filter,
            user_agent=request.headers.get("User-Agent"),
            remote_addr=request.remote_addr,
        )
        
        # For now, we don't support gateway filtering in the service,
        # so we'll just call the existing reconcile_pending_payments method
        summary = service.reconcile_pending_payments(dry_run=schema.dry_run)
        
        # Build details from the summary if available
        details = []
        if "details" in summary:
            for detail in summary["details"]:
                details.append({
                    "payment_id": detail.get("payment_id"),
                    "gateway": detail.get("gateway"),
                    "result": detail.get("result"),
                    "previous_status": detail.get("previous_status"),
                    "new_status": detail.get("new_status"),
                })
        
        # Log completion for audit
        logger.info(
            "payments.reconciliation.manual_completed",
            dry_run=schema.dry_run,
            total_candidates=summary["total_candidates"],
            processed=summary["updated"],
            skipped=summary["skipped"],
        )
        
        response = PaymentReconciliationResponse(
            total_candidates=summary["total_candidates"],
            processed=summary["updated"],
            skipped=summary["skipped"],
            details=details,
            dry_run=schema.dry_run,
        )
        
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": [str(e) for e in error.errors()]}), 422
    except Exception as error:
        # Log error for audit
        try:
            from solmaior_backend.logging.config import structlog
            logger = structlog.get_logger("payments.reconciliation")
        except ImportError:
            import logging
            logger = logging.getLogger("payments.reconciliation")
            
        logger.error(
            "payments.reconciliation.manual_failed",
            error=str(error),
            dry_run=schema.dry_run if 'schema' in locals() else "unknown",
        )
        return jsonify({"detail": f"Erro na conciliação: {str(error)}"}), 500

    return jsonify(response.model_dump(mode="json"))


__all__ = ["payments_bp"]
