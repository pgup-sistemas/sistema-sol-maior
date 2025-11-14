"""REST endpoints for subscriptions and payment plans."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.subscriptions import (
    PaymentPlanCreate,
    PaymentPlanUpdate,
    PaymentPlanResponse,
    PaymentPlanListResponse,
    SubscriptionCreate,
    SubscriptionUpdate,
    SubscriptionResponse,
    SubscriptionWithDetails,
    SubscriptionListResponse,
    SubscriptionCancelRequest,
    SubscriptionSuspendRequest,
)
from solmaior_backend.services.subscription_service import SubscriptionService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.middleware.tenant import TenantMiddleware
from solmaior_backend.extensions import db

subscriptions_bp = Blueprint("subscriptions", __name__, url_prefix="/subscriptions")

# Initialize middleware
tenant_middleware = TenantMiddleware(lambda: db.session)


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> SubscriptionService:
    """Get subscription service instance."""
    return SubscriptionService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


# ===== PAYMENT PLAN ENDPOINTS =====

@subscriptions_bp.get("/payment-plans")
def list_payment_plans():
    """List all payment plans."""
    service = _service()
    
    try:
        is_active = request.args.get("is_active")
        is_active_parsed = None if is_active is None else is_active.lower() == "true"
        
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        plans, total = service.list_payment_plans(
            is_active=is_active_parsed,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = PaymentPlanListResponse(
            items=[PaymentPlanResponse.model_validate(p) for p in plans],
            total=total,
            page=page,
            per_page=per_page,
            pages=pages,
        )
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/payment-plans")
def create_payment_plan():
    """Create a new payment plan."""
    service = _service()
    
    try:
        data = PaymentPlanCreate(**request.get_json())
        
        plan = service.create_payment_plan(
            name=data.name,
            amount=data.amount,
            billing_cycle=data.billing_cycle,
            description=data.description,
            setup_fee=data.setup_fee,
            is_active=data.is_active,
        )
        
        response = PaymentPlanResponse.model_validate(plan)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.get("/payment-plans/<plan_id>")
def get_payment_plan(plan_id: str):
    """Get a payment plan by ID."""
    service = _service()
    
    try:
        plan_uuid = _parse_uuid(plan_id)
        plan = service.get_payment_plan(plan_uuid)
        
        response = PaymentPlanResponse.model_validate(plan)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.put("/payment-plans/<plan_id>")
def update_payment_plan(plan_id: str):
    """Update a payment plan."""
    service = _service()
    
    try:
        plan_uuid = _parse_uuid(plan_id)
        data = PaymentPlanUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        plan = service.update_payment_plan(plan_uuid, **updates)
        
        response = PaymentPlanResponse.model_validate(plan)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


# ===== SUBSCRIPTION ENDPOINTS =====

@subscriptions_bp.get("/")
@tenant_middleware.require_tenant
def list_subscriptions():
    """List subscriptions with advanced filters."""
    service = _service()

    try:
        # Basic filters
        student_id = request.args.get("student_id")
        status = request.args.get("status")
        student_name = request.args.get("student_name")
        plan_type = request.args.get("plan_type")

        # Advanced filters
        start_date_from = request.args.get("start_date_from")
        start_date_to = request.args.get("start_date_to")
        next_billing_from = request.args.get("next_billing_from")
        next_billing_to = request.args.get("next_billing_to")
        amount_min = request.args.get("amount_min", type=float)
        amount_max = request.args.get("amount_max", type=float)

        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page

        # Parse dates
        from datetime import datetime
        start_date_from_parsed = None
        start_date_to_parsed = None
        next_billing_from_parsed = None
        next_billing_to_parsed = None

        if start_date_from:
            try:
                start_date_from_parsed = datetime.strptime(start_date_from, '%Y-%m-%d').date()
            except ValueError:
                pass
        if start_date_to:
            try:
                start_date_to_parsed = datetime.strptime(start_date_to, '%Y-%m-%d').date()
            except ValueError:
                pass
        if next_billing_from:
            try:
                next_billing_from_parsed = datetime.strptime(next_billing_from, '%Y-%m-%d').date()
            except ValueError:
                pass
        if next_billing_to:
            try:
                next_billing_to_parsed = datetime.strptime(next_billing_to, '%Y-%m-%d').date()
            except ValueError:
                pass

        subscriptions, total = service.list_subscriptions(
            student_id=_parse_uuid(student_id),
            status=status,
            student_name=student_name,
            plan_type=plan_type,
            start_date_from=start_date_from_parsed,
            start_date_to=start_date_to_parsed,
            next_billing_from=next_billing_from_parsed,
            next_billing_to=next_billing_to_parsed,
            amount_min=amount_min,
            amount_max=amount_max,
            limit=per_page,
            offset=offset,
        )

        pages = (total + per_page - 1) // per_page

        response = SubscriptionListResponse(
            items=[SubscriptionResponse.model_validate(s) for s in subscriptions],
            total=total,
            page=page,
            per_page=per_page,
            pages=pages,
        )

        return jsonify(response.model_dump(mode="json")), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/")
def create_subscription():
    """Create a new subscription."""
    service = _service()
    
    try:
        data = SubscriptionCreate(**request.get_json())
        
        subscription = service.create_subscription(
            student_id=data.student_id,
            contract_id=data.contract_id,
            plan_id=data.plan_id,
            amount=data.amount,
            start_date=data.start_date,
            billing_cycle=data.billing_cycle,
            trial_end_date=data.trial_end_date,
            auto_renew=data.auto_renew,
        )
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.get("/<subscription_id>")
def get_subscription(subscription_id: str):
    """Get a subscription by ID."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        subscription = service.get_subscription(subscription_uuid)
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.put("/<subscription_id>")
def update_subscription(subscription_id: str):
    """Update a subscription."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        data = SubscriptionUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        subscription = service.update_subscription(subscription_uuid, **updates)
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/<subscription_id>/activate")
def activate_subscription(subscription_id: str):
    """Activate a pending subscription."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        subscription = service.activate_subscription(subscription_uuid)
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/<subscription_id>/suspend")
def suspend_subscription(subscription_id: str):
    """Suspend an active subscription."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        data = SubscriptionSuspendRequest(**request.get_json())
        
        subscription = service.suspend_subscription(
            subscription_uuid,
            reason=data.reason,
        )
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/<subscription_id>/resume")
def resume_subscription(subscription_id: str):
    """Resume a suspended subscription."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        subscription = service.resume_subscription(subscription_uuid)
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/<subscription_id>/cancel")
def cancel_subscription(subscription_id: str):
    """Cancel a subscription."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        data = SubscriptionCancelRequest(**request.get_json())
        
        subscription = service.cancel_subscription(
            subscription_uuid,
            reason=data.reason,
            immediate=data.immediate,
        )
        
        response = SubscriptionResponse.model_validate(subscription)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/<subscription_id>/generate-payment")
def generate_subscription_payment(subscription_id: str):
    """Generate payment for current billing cycle."""
    service = _service()
    
    try:
        subscription_uuid = _parse_uuid(subscription_id)
        payment = service.generate_subscription_payment(subscription_uuid)
        
        # Return payment info
        return jsonify({
            "message": "Payment generated successfully",
            "payment_id": str(payment.id),
            "amount": str(payment.amount),
            "due_date": payment.due_date.isoformat(),
        }), 201
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/bulk-activate")
def bulk_activate_subscriptions():
    """Bulk activate multiple subscriptions."""
    service = _service()

    try:
        data = request.get_json()
        subscription_ids = data.get("subscription_ids", [])

        if not subscription_ids:
            return jsonify({"detail": "No subscription IDs provided"}), 400

        uuid_ids = [_parse_uuid(id) for id in subscription_ids]
        result = service.bulk_activate_subscriptions(uuid_ids)

        return jsonify({
            "message": f"Bulk activation completed",
            "successful": result["successful"],
            "failed": result["failed"]
        }), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/bulk-suspend")
def bulk_suspend_subscriptions():
    """Bulk suspend multiple subscriptions."""
    service = _service()

    try:
        data = request.get_json()
        subscription_ids = data.get("subscription_ids", [])
        reason = data.get("reason", "Suspended via bulk operation")

        if not subscription_ids:
            return jsonify({"detail": "No subscription IDs provided"}), 400

        uuid_ids = [_parse_uuid(id) for id in subscription_ids]
        result = service.bulk_suspend_subscriptions(uuid_ids, reason)

        return jsonify({
            "message": f"Bulk suspension completed",
            "successful": result["successful"],
            "failed": result["failed"]
        }), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/bulk-cancel")
def bulk_cancel_subscriptions():
    """Bulk cancel multiple subscriptions."""
    service = _service()

    try:
        data = request.get_json()
        subscription_ids = data.get("subscription_ids", [])
        reason = data.get("reason", "Cancelled via bulk operation")
        immediate = data.get("immediate", False)

        if not subscription_ids:
            return jsonify({"detail": "No subscription IDs provided"}), 400

        uuid_ids = [_parse_uuid(id) for id in subscription_ids]
        result = service.bulk_cancel_subscriptions(uuid_ids, reason, immediate)

        return jsonify({
            "message": f"Bulk cancellation completed",
            "successful": result["successful"],
            "failed": result["failed"]
        }), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/bulk-generate-payments")
def bulk_generate_payments():
    """Bulk generate payments for multiple subscriptions."""
    service = _service()

    try:
        data = request.get_json()
        subscription_ids = data.get("subscription_ids", [])

        if not subscription_ids:
            return jsonify({"detail": "No subscription IDs provided"}), 400

        uuid_ids = [_parse_uuid(id) for id in subscription_ids]
        result = service.bulk_generate_payments(uuid_ids)

        return jsonify({
            "message": f"Bulk payment generation completed",
            "successful": result["successful"],
            "failed": result["failed"]
        }), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.get("/<subscription_id>/payments")
def get_subscription_payments(subscription_id: str):
    """Get all payments for a subscription."""
    service = _service()

    try:
        subscription_uuid = _parse_uuid(subscription_id)
        payments = service.get_subscription_payments(subscription_uuid)

        # Return basic payment info
        payment_data = []
        for payment in payments:
            payment_data.append({
                "id": str(payment.id),
                "amount": float(payment.amount),
                "due_date": payment.due_date.isoformat(),
                "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
                "status": payment.status,
                "payment_method": payment.payment_method,
            })

        return jsonify({"payments": payment_data}), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.get("/<subscription_id>/payment-stats")
def get_subscription_payment_stats(subscription_id: str):
    """Get payment statistics for a subscription."""
    service = _service()

    try:
        subscription_uuid = _parse_uuid(subscription_id)
        stats = service.get_subscription_payment_stats(subscription_uuid)

        return jsonify(stats), 200

    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@subscriptions_bp.post("/process-due")
def process_due_subscriptions():
    """Process all subscriptions due for billing (batch operation)."""
    service = _service()

    try:
        target_date_str = request.args.get("target_date")
        target_date = date.fromisoformat(target_date_str) if target_date_str else None

        payments = service.process_due_subscriptions(target_date)

        return jsonify({
            "message": f"Processed {len(payments)} subscriptions",
            "payments_generated": len(payments),
            "payment_ids": [str(p.id) for p in payments],
        }), 200

    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
