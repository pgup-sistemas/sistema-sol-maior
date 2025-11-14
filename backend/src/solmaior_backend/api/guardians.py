"""REST endpoints for guardian resources."""

from __future__ import annotations

from typing import Any
from uuid import UUID

# ruff: noqa: D401

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.guardians import (
    GuardianCreate,
    GuardianListResponse,
    GuardianResponse,
    GuardianUpdate,
)
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.guardians import GuardiansService


def _parse_int(value: str | None, default: int) -> int:
    try:
        if value is None:
            return default
        parsed = int(value)
        return parsed if parsed > 0 else default
    except (TypeError, ValueError):
        return default


def _guardian_to_schema(guardian: Any) -> GuardianResponse:
    return GuardianResponse.model_validate(guardian)


def _handle_service_validation(error: ValidationError):
    return jsonify({"detail": str(error)}), 400


def _handle_not_found(error: NotFoundError):
    return jsonify({"detail": str(error)}), 404


def _handle_pydantic_error(error: PydanticValidationError):
    return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422


def _get_service() -> GuardiansService:
    return GuardiansService()


guardians_bp = Blueprint("guardians", __name__, url_prefix="/guardians")


@guardians_bp.get("/")
def list_guardians():
    service = _get_service()
    search = request.args.get("search")
    page = _parse_int(request.args.get("page"), 1)
    page_size = _parse_int(request.args.get("page_size"), GuardiansService.DEFAULT_PAGE_SIZE)

    data = service.list_guardians(search=search, page=page, page_size=page_size)
    response = GuardianListResponse(
        items=[_guardian_to_schema(item) for item in data["items"]],
        total=data["total"],
        page=data["page"],
        page_size=data["page_size"],
    )
    return jsonify(response.model_dump(mode="json"))


@guardians_bp.post("/")
def create_guardian():
    service = _get_service()
    payload = request.get_json(silent=True) or {}
    try:
        schema = GuardianCreate.model_validate(payload)
    except PydanticValidationError as error:
        return _handle_pydantic_error(error)

    try:
        guardian = service.create_guardian(schema.model_dump())
    except ValidationError as error:
        return _handle_service_validation(error)

    response = _guardian_to_schema(guardian)
    return jsonify(response.model_dump(mode="json")), 201


@guardians_bp.get("/<uuid:guardian_id>")
def get_guardian(guardian_id: UUID):
    service = _get_service()
    try:
        guardian = service.get_guardian(guardian_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = _guardian_to_schema(guardian)
    return jsonify(response.model_dump(mode="json"))


@guardians_bp.patch("/<uuid:guardian_id>")
def update_guardian(guardian_id: UUID):
    service = _get_service()
    payload = request.get_json(silent=True) or {}
    try:
        schema = GuardianUpdate.model_validate(payload)
    except PydanticValidationError as error:
        return _handle_pydantic_error(error)

    try:
        guardian = service.update_guardian(guardian_id, schema.model_dump(exclude_none=True))
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_service_validation(error)

    response = _guardian_to_schema(guardian)
    return jsonify(response.model_dump(mode="json"))


@guardians_bp.delete("/<uuid:guardian_id>")
def delete_guardian(guardian_id: UUID):
    service = _get_service()
    try:
        service.delete_guardian(guardian_id)
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_service_validation(error)

    return "", 204


__all__ = ["guardians_bp"]
