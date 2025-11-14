"""REST endpoints for secure file uploads."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, jsonify, request
from werkzeug.datastructures import FileStorage

from solmaior_backend.api.schemas.uploads import FileUploadResponse
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.uploads import FileUploadService

uploads_bp = Blueprint("uploads", __name__, url_prefix="/uploads")


def _service() -> FileUploadService:
    return FileUploadService()


def _handle_validation(error: ValidationError):
    detail = getattr(error, "errors", lambda: None)()
    if detail:
        return jsonify({"detail": "Erro de validação", "errors": detail}), 422
    return jsonify({"detail": str(error)}), 400


def _handle_not_found(error: NotFoundError):
    return jsonify({"detail": str(error)}), 404


@uploads_bp.post("/")
def upload_file():
    service = _service()
    if "file" not in request.files:
        return jsonify({"detail": "Arquivo é obrigatório"}), 400

    file: FileStorage = request.files["file"]
    payload = request.form or {}

    try:
        record = service.upload_file(
            file,
            uploaded_by=payload.get("uploaded_by"),
            entity_type=payload.get("entity_type"),
            entity_id=payload.get("entity_id"),
            is_public=payload.get("is_public", "false").lower() == "true",
            expires_at=None,
            file_type=payload.get("file_type"),
        )
    except ValidationError as error:
        return _handle_validation(error)

    response = FileUploadResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json")), 201


@uploads_bp.get("/<uuid:upload_id>")
def get_upload(upload_id: UUID):
    service = _service()

    try:
        record = service.get_upload(upload_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    response = FileUploadResponse.model_validate(record)
    return jsonify(response.model_dump(mode="json"))


@uploads_bp.delete("/<uuid:upload_id>")
def delete_upload(upload_id: UUID):
    service = _service()

    try:
        service.delete_upload(upload_id)
    except NotFoundError as error:
        return _handle_not_found(error)

    return "", 204


__all__ = ["uploads_bp"]
