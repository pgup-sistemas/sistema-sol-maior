"""Endpoints for managing student-guardian associations."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.student_guardians import (
    StudentGuardianCreate,
    StudentGuardianResponse,
    StudentGuardianUpdate,
)
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.student_guardians import StudentGuardiansService

student_guardians_bp = Blueprint("student_guardians", __name__, url_prefix="/student-guardians")


def _service() -> StudentGuardiansService:
    return StudentGuardiansService()


def _link_to_schema(link: Any) -> StudentGuardianResponse:
    return StudentGuardianResponse.model_validate(link)


def _handle_validation(error: ValidationError):
    return jsonify({"detail": str(error)}), 400


def _handle_not_found(error: NotFoundError):
    return jsonify({"detail": str(error)}), 404


def _handle_pydantic(error: PydanticValidationError):
    return jsonify({"detail": "Erro de validação", "errors": error.errors()}), 422


@student_guardians_bp.get("/")
def list_links():
    service = _service()
    student_id = request.args.get("student_id")
    try:
        filters = {}
        if student_id:
            filters["student_id"] = UUID(student_id)
    except (ValueError, TypeError):
        return _handle_validation(ValidationError("student_id inválido"))

    links = service.list_links(**filters)
    response = [_link_to_schema(link).model_dump(mode="json") for link in links]
    return jsonify(response)


@student_guardians_bp.post("/")
def create_link():
    service = _service()
    payload = request.get_json(silent=True) or {}
    try:
        schema = StudentGuardianCreate.model_validate(payload)
    except PydanticValidationError as error:
        return _handle_pydantic(error)

    try:
        link = service.create_link(schema.model_dump())
    except ValidationError as error:
        return _handle_validation(error)

    response = _link_to_schema(link)
    return jsonify(response.model_dump(mode="json")), 201


@student_guardians_bp.patch("/<uuid:link_id>")
def update_link(link_id: UUID):
    service = _service()
    payload = request.get_json(silent=True) or {}
    try:
        schema = StudentGuardianUpdate.model_validate(payload)
    except PydanticValidationError as error:
        return _handle_pydantic(error)

    try:
        link = service.update_link(link_id, schema.model_dump(exclude_none=True))
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    response = _link_to_schema(link)
    return jsonify(response.model_dump(mode="json"))


@student_guardians_bp.delete("/<uuid:link_id>")
def delete_link(link_id: UUID):
    service = _service()
    try:
        service.delete_link(link_id)
    except NotFoundError as error:
        return _handle_not_found(error)
    except ValidationError as error:
        return _handle_validation(error)

    return "", 204


__all__ = ["student_guardians_bp"]
