"""REST endpoints for contract management."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.contracts import (
    ContractCreate,
    ContractListResponse,
    ContractPDFResponse,
    ContractResponse,
    ContractSignRequest,
    ContractUpdate,
)
from solmaior_backend.services.contracts import ContractService
from solmaior_backend.services.exceptions import NotFoundError, ValidationError

contracts_bp = Blueprint("contracts", __name__, url_prefix="/contracts")


def _service() -> ContractService:
    return ContractService()


def _handle_validation(error: ValidationError):
    return jsonify({"detail": str(error)}), 400


def _handle_not_found(error: NotFoundError):
    return jsonify({"detail": str(error)}), 404


@contracts_bp.get("/")
def list_contracts():
    service = _service()
    status = request.args.getlist("status") or None
    student_id = request.args.get("student_id")
    course_id = request.args.get("course_id")

    try:
        records = service.list_contracts(
            status=status,
            student_id=student_id,
            course_id=course_id,
        )
    except ValidationError as error:
        return _handle_validation(error)

    response = ContractListResponse(
        items=[ContractResponse.model_validate(record) for record in records]
    )
    return jsonify(response.model_dump(mode="json"))


@contracts_bp.post("/")
def create_contract():
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = ContractCreate.model_validate(payload)
        record = service.create_contract(schema.model_dump())
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except ValidationError as error:
        return _handle_validation(error)

    response = ContractResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json")), 201


@contracts_bp.get("/<uuid:contract_id>")
def get_contract(contract_id: UUID):
    service = _service()

    try:
        record = service.get_contract(contract_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = ContractResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@contracts_bp.put("/<uuid:contract_id>")
def update_contract(contract_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = ContractUpdate.model_validate(payload)
        record = service.update_contract(contract_id, schema.model_dump(exclude_none=True))
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = ContractResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@contracts_bp.post("/<uuid:contract_id>/sign")
def sign_contract(contract_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}

    try:
        schema = ContractSignRequest.model_validate(payload)
        record = service.sign_contract(
            contract_id,
            signed_by=schema.signed_by,
            ip_address=schema.ip_address,
            signed_pdf_url=schema.signed_pdf_url,
        )
    except PydanticValidationError as error:
        return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = ContractResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@contracts_bp.get("/<uuid:contract_id>/pdf")
def generate_pdf(contract_id: UUID):
    service = _service()

    try:
        pdf_url = service.generate_pdf_stub(contract_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = ContractPDFResponse(pdf_document_url=pdf_url)
    return jsonify(response.model_dump(mode="json"))


@contracts_bp.delete("/<uuid:contract_id>")
def cancel_contract(contract_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}
    reason = payload.get("reason")

    try:
        record = service.cancel_contract(contract_id, reason=reason)
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = ContractResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


__all__ = ["contracts_bp"]
