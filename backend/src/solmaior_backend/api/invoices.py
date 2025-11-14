"""REST endpoints for invoices."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.invoices import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    InvoiceWithItems,
    InvoiceListResponse,
    InvoiceSendRequest,
    InvoiceStats,
)
from solmaior_backend.services.invoice_service import InvoiceService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

invoices_bp = Blueprint("invoices", __name__, url_prefix="/invoices")


def _parse_uuid(value: str | UUID | None) -> UUID | None:
    """Parse UUID from string."""
    if value is None:
        return None
    try:
        return UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ValidationError("Invalid UUID") from exc


def _service() -> InvoiceService:
    """Get invoice service instance."""
    return InvoiceService()


def _handle_validation_error(error: ValidationError | PydanticValidationError):
    """Handle validation errors."""
    if isinstance(error, PydanticValidationError):
        return jsonify({"detail": "Validation error", "errors": error.errors()}), 422
    return jsonify({"detail": str(error)}), 422


def _handle_not_found(error: NotFoundError):
    """Handle not found errors."""
    return jsonify({"detail": str(error)}), 404


@invoices_bp.get("/")
def list_invoices():
    """List invoices with filters."""
    service = _service()
    
    try:
        student_id = request.args.get("student_id")
        status = request.args.get("status")
        start_date_str = request.args.get("start_date")
        end_date_str = request.args.get("end_date")
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))
        offset = (page - 1) * per_page
        
        start_date = date.fromisoformat(start_date_str) if start_date_str else None
        end_date = date.fromisoformat(end_date_str) if end_date_str else None
        
        invoices, total = service.list_invoices(
            student_id=_parse_uuid(student_id),
            status=status,
            start_date=start_date,
            end_date=end_date,
            limit=per_page,
            offset=offset,
        )
        
        pages = (total + per_page - 1) // per_page
        
        response = InvoiceListResponse(
            items=[InvoiceResponse.model_validate(inv) for inv in invoices],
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


@invoices_bp.post("/")
def create_invoice():
    """Create a new invoice with items."""
    service = _service()
    
    try:
        data = InvoiceCreate(**request.get_json())
        
        # Convert items to dict format
        items_data = [item.model_dump() for item in data.items]
        
        invoice = service.create_invoice(
            student_id=data.student_id,
            invoice_number=data.invoice_number,
            issue_date=data.issue_date,
            due_date=data.due_date,
            items=items_data,
            discount=data.discount,
            taxes=data.taxes,
            notes=data.notes,
        )
        
        # Load items for response
        items = service.list_invoice_items(invoice.id)
        
        response = InvoiceWithItems.model_validate(invoice)
        response.items = [item for item in items]
        
        return jsonify(response.model_dump(mode="json")), 201
        
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except NotFoundError as e:
        return _handle_not_found(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.get("/<invoice_id>")
def get_invoice(invoice_id: str):
    """Get an invoice by ID with items."""
    service = _service()
    
    try:
        invoice_uuid = _parse_uuid(invoice_id)
        invoice = service.get_invoice(invoice_uuid, include_items=True)
        
        # Get items
        items = service.list_invoice_items(invoice_uuid)
        
        response = InvoiceWithItems.model_validate(invoice)
        response.items = [item for item in items]
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.get("/by-number/<invoice_number>")
def get_invoice_by_number(invoice_number: str):
    """Get an invoice by invoice number."""
    service = _service()
    
    try:
        invoice = service.get_invoice_by_number(invoice_number)
        
        # Get items
        items = service.list_invoice_items(invoice.id)
        
        response = InvoiceWithItems.model_validate(invoice)
        response.items = [item for item in items]
        
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.put("/<invoice_id>")
def update_invoice(invoice_id: str):
    """Update an invoice."""
    service = _service()
    
    try:
        invoice_uuid = _parse_uuid(invoice_id)
        data = InvoiceUpdate(**request.get_json())
        
        updates = data.model_dump(exclude_unset=True)
        invoice = service.update_invoice(invoice_uuid, **updates)
        
        response = InvoiceResponse.model_validate(invoice)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except PydanticValidationError as e:
        return _handle_validation_error(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.post("/<invoice_id>/send")
def send_invoice(invoice_id: str):
    """Mark invoice as sent (and optionally send via email)."""
    service = _service()
    
    try:
        invoice_uuid = _parse_uuid(invoice_id)
        data = request.get_json() or {}
        
        # For now, just mark as sent
        # TODO: Integrate with email service
        invoice = service.mark_invoice_sent(invoice_uuid)
        
        response = InvoiceResponse.model_validate(invoice)
        return jsonify({
            "message": "Invoice marked as sent",
            "invoice": response.model_dump(mode="json"),
        }), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.post("/<invoice_id>/mark-paid")
def mark_invoice_paid(invoice_id: str):
    """Mark an invoice as paid."""
    service = _service()
    
    try:
        invoice_uuid = _parse_uuid(invoice_id)
        data = request.get_json() or {}
        payment_id = data.get("payment_id")
        
        invoice = service.mark_invoice_paid(
            invoice_uuid,
            payment_id=_parse_uuid(payment_id) if payment_id else None,
        )
        
        response = InvoiceResponse.model_validate(invoice)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.post("/<invoice_id>/mark-overdue")
def mark_invoice_overdue(invoice_id: str):
    """Mark an invoice as overdue."""
    service = _service()
    
    try:
        invoice_uuid = _parse_uuid(invoice_id)
        invoice = service.mark_invoice_overdue(invoice_uuid)
        
        response = InvoiceResponse.model_validate(invoice)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.post("/<invoice_id>/cancel")
def cancel_invoice(invoice_id: str):
    """Cancel an invoice."""
    service = _service()
    
    try:
        invoice_uuid = _parse_uuid(invoice_id)
        invoice = service.cancel_invoice(invoice_uuid)
        
        response = InvoiceResponse.model_validate(invoice)
        return jsonify(response.model_dump(mode="json")), 200
        
    except NotFoundError as e:
        return _handle_not_found(e)
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.post("/process-overdue")
def process_overdue_invoices():
    """Process all overdue invoices (batch operation)."""
    service = _service()
    
    try:
        overdue_invoices = service.process_overdue_invoices()
        
        return jsonify({
            "message": f"Processed {len(overdue_invoices)} overdue invoices",
            "invoices_count": len(overdue_invoices),
            "invoice_ids": [str(inv.id) for inv in overdue_invoices],
        }), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.post("/generate-number")
def generate_invoice_number():
    """Generate a unique invoice number."""
    service = _service()
    
    try:
        prefix = request.args.get("prefix", "INV")
        invoice_number = service.generate_invoice_number(prefix)
        
        return jsonify({
            "invoice_number": invoice_number,
        }), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500


@invoices_bp.get("/stats")
def get_invoice_stats():
    """Get invoice statistics."""
    service = _service()
    
    try:
        start_date_str = request.args.get("start_date")
        end_date_str = request.args.get("end_date")
        
        start_date = date.fromisoformat(start_date_str) if start_date_str else None
        end_date = date.fromisoformat(end_date_str) if end_date_str else None
        
        stats = service.get_invoice_stats(
            start_date=start_date,
            end_date=end_date,
        )
        
        response = InvoiceStats(**stats)
        return jsonify(response.model_dump(mode="json")), 200
        
    except ValidationError as e:
        return _handle_validation_error(e)
    except Exception as e:
        return jsonify({"detail": f"Internal error: {str(e)}"}), 500
