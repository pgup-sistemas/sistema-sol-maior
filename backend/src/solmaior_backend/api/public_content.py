"""API endpoints for managing CMS public content."""

from __future__ import annotations

from typing import Any, Callable, Dict, Tuple, Type
from uuid import UUID

from flask import Blueprint, Response, jsonify, g, request
from pydantic import BaseModel, ValidationError as PydanticValidationError

from solmaior_backend.api.schemas.public_content import (
    PublicBannerCreate,
    PublicBannerResponse,
    PublicBannerUpdate,
    PublicContentRollbackRequest,
    PublicCourseHighlightCreate,
    PublicCourseHighlightResponse,
    PublicCourseHighlightUpdate,
    PublicEventContentCreate,
    PublicEventContentResponse,
    PublicEventContentUpdate,
    PublicLibraryItemCreate,
    PublicLibraryItemResponse,
    PublicLibraryItemUpdate,
    PublicNewsCreate,
    PublicNewsResponse,
    PublicNewsUpdate,
    PublicTestimonialCreate,
    PublicTestimonialResponse,
    PublicTestimonialUpdate,
)
from solmaior_backend.db.models.extended import PublicContentStatus, PublicContentType
from solmaior_backend.extensions import db
from solmaior_backend.middleware.auth import AuthMiddleware
from solmaior_backend.middleware.tenant import TenantMiddleware
from solmaior_backend.services.exceptions import NotFoundError, ValidationError
from solmaior_backend.services.public_content import PublicContentService


def _commit() -> None:
    db.session.commit()


def get_db_session():
    """Provide SQLAlchemy session for middleware."""

    return db.session


auth_middleware = AuthMiddleware(get_db_session)
tenant_middleware = TenantMiddleware(get_db_session)

public_content_bp = Blueprint(
    "public_content", __name__, url_prefix="/public-content"
)


class StatusChangeRequest(BaseModel):
    """Schema for status transition requests."""

    status: PublicContentStatus


_CONTENT_SCHEMAS: Dict[
    PublicContentType,
    Dict[str, Type[BaseModel]],
] = {
    PublicContentType.BANNER: {
        "create": PublicBannerCreate,
        "update": PublicBannerUpdate,
        "response": PublicBannerResponse,
    },
    PublicContentType.COURSE_HIGHLIGHT: {
        "create": PublicCourseHighlightCreate,
        "update": PublicCourseHighlightUpdate,
        "response": PublicCourseHighlightResponse,
    },
    PublicContentType.TESTIMONIAL: {
        "create": PublicTestimonialCreate,
        "update": PublicTestimonialUpdate,
        "response": PublicTestimonialResponse,
    },
    PublicContentType.NEWS: {
        "create": PublicNewsCreate,
        "update": PublicNewsUpdate,
        "response": PublicNewsResponse,
    },
    PublicContentType.EVENT: {
        "create": PublicEventContentCreate,
        "update": PublicEventContentUpdate,
        "response": PublicEventContentResponse,
    },
    PublicContentType.LIBRARY_ITEM: {
        "create": PublicLibraryItemCreate,
        "update": PublicLibraryItemUpdate,
        "response": PublicLibraryItemResponse,
    },
}


def _resolve_content_type(raw: str) -> PublicContentType:
    try:
        return PublicContentType(raw)
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValidationError(f"Unsupported content type: {raw}") from exc


def _schemas_for(content_type: PublicContentType) -> Dict[str, Type[BaseModel]]:
    if content_type not in _CONTENT_SCHEMAS:
        raise ValidationError(f"Unsupported content type: {content_type}")
    return _CONTENT_SCHEMAS[content_type]


def _service() -> PublicContentService:
    return PublicContentService()


def _ensure_user_id() -> UUID:
    user_id = getattr(g, "current_user_id", None)
    if not user_id:
        raise ValidationError("Current user context is missing")
    return UUID(str(user_id))


def _handle_service_error(error: ValidationError | PydanticValidationError) -> Tuple[dict, int]:
    if isinstance(error, PydanticValidationError):
        return {"detail": "Validation error", "errors": error.errors()}, 422
    return {"detail": str(error)}, 422


def _serialize_response(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json")


def _build_list_response(items: list[BaseModel]) -> dict[str, Any]:
    return {"items": [_serialize_response(item) for item in items], "total": len(items)}


# ---------------------------------------------------------------------------
# CRUD endpoints
# ---------------------------------------------------------------------------


@public_content_bp.get("/<string:content_type>")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def list_content(content_type: str):
    try:
        content_type_enum = _resolve_content_type(content_type)
        schemas = _schemas_for(content_type_enum)
        status_param = request.args.get("status")
        status_enum = None
        if status_param:
            try:
                status_enum = PublicContentStatus(status_param)
            except ValueError as exc:
                raise ValidationError("Invalid status filter") from exc

        service = _service()
        records = service.list(content_type_enum, status=status_enum)
        response_schema: Type[BaseModel] = schemas["response"]
        payload = [
            response_schema.model_validate(record) for record in records
        ]
        return jsonify(_build_list_response(payload))
    except (ValidationError, PydanticValidationError) as error:
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        return jsonify({"detail": str(error)}), 500


@public_content_bp.post("/<string:content_type>")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def create_content(content_type: str):
    try:
        content_type_enum = _resolve_content_type(content_type)
        schemas = _schemas_for(content_type_enum)
        payload = schemas["create"](**(request.get_json(silent=True) or {}))
        service = _service()
        instance = service.create(
            content_type=content_type_enum,
            data=payload.model_dump(exclude_none=True),
            user_id=_ensure_user_id(),
        )
        response_schema: Type[BaseModel] = schemas["response"]
        response_model = response_schema.model_validate(instance)
        _commit()
        return jsonify(_serialize_response(response_model)), 201
    except NotFoundError as error:
        _rollback()
        return jsonify({"detail": str(error)}), 404
    except (ValidationError, PydanticValidationError) as error:
        _rollback()
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        _rollback()
        return jsonify({"detail": str(error)}), 500


@public_content_bp.get("/<string:content_type>/<uuid:content_id>")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def retrieve_content(content_type: str, content_id: UUID):
    try:
        content_type_enum = _resolve_content_type(content_type)
        schemas = _schemas_for(content_type_enum)
        service = _service()
        instance = service.get(content_type_enum, content_id)
        response_schema: Type[BaseModel] = schemas["response"]
        return jsonify(_serialize_response(response_schema.model_validate(instance)))
    except NotFoundError as error:
        return jsonify({"detail": str(error)}), 404
    except ValidationError as error:
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        return jsonify({"detail": str(error)}), 500


@public_content_bp.patch("/<string:content_type>/<uuid:content_id>")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def update_content(content_type: str, content_id: UUID):
    try:
        content_type_enum = _resolve_content_type(content_type)
        schemas = _schemas_for(content_type_enum)
        payload = schemas["update"](**(request.get_json(silent=True) or {}))
        service = _service()
        instance = service.update(
            content_type=content_type_enum,
            content_id=content_id,
            data=payload.model_dump(exclude_unset=True, exclude_none=True),
            user_id=_ensure_user_id(),
        )
        response_schema: Type[BaseModel] = schemas["response"]
        response_payload = _serialize_response(
            response_schema.model_validate(instance)
        )
        _commit()
        return jsonify(response_payload)
    except NotFoundError as error:
        _rollback()
        return jsonify({"detail": str(error)}), 404
    except (ValidationError, PydanticValidationError) as error:
        _rollback()
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        _rollback()
        return jsonify({"detail": str(error)}), 500


@public_content_bp.delete("/<string:content_type>/<uuid:content_id>")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def delete_content(content_type: str, content_id: UUID):
    try:
        content_type_enum = _resolve_content_type(content_type)
        service = _service()
        service.delete(
            content_type=content_type_enum,
            content_id=content_id,
            user_id=_ensure_user_id(),
        )
        _commit()
        return Response(status=204)
    except NotFoundError as error:
        _rollback()
        return jsonify({"detail": str(error)}), 404
    except ValidationError as error:
        _rollback()
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        _rollback()
        return jsonify({"detail": str(error)}), 500


# ---------------------------------------------------------------------------
# Status transitions and rollback
# ---------------------------------------------------------------------------


@public_content_bp.put("/<string:content_type>/<uuid:content_id>/status")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def change_content_status(content_type: str, content_id: UUID):
    try:
        content_type_enum = _resolve_content_type(content_type)
        schemas = _schemas_for(content_type_enum)
        payload = StatusChangeRequest(**(request.get_json(silent=True) or {}))
        service = _service()
        instance = service.change_status(
            content_type=content_type_enum,
            content_id=content_id,
            status=payload.status,
            user_id=_ensure_user_id(),
        )
        response_schema: Type[BaseModel] = schemas["response"]
        response_payload = _serialize_response(
            response_schema.model_validate(instance)
        )
        _commit()
        return jsonify(response_payload)
    except NotFoundError as error:
        _rollback()
        return jsonify({"detail": str(error)}), 404
    except (ValidationError, PydanticValidationError) as error:
        _rollback()
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        _rollback()
        return jsonify({"detail": str(error)}), 500


@public_content_bp.post("/<string:content_type>/<uuid:content_id>/rollback")
@auth_middleware.require_auth
@auth_middleware.require_permissions(["cms.manage"])
@tenant_middleware.require_tenant
def rollback_content(content_type: str, content_id: UUID):
    try:
        _resolve_content_type(content_type)
        payload = PublicContentRollbackRequest(**(request.get_json(silent=True) or {}))
        service = _service()
        instance = service.rollback(
            version_id=payload.version_id,
            user_id=_ensure_user_id(),
        )
        schemas = _schemas_for(instance.content_type)
        response_schema: Type[BaseModel] = schemas["response"]
        response_payload = _serialize_response(
            response_schema.model_validate(instance)
        )
        _commit()
        return jsonify(response_payload)
    except NotFoundError as error:
        _rollback()
        return jsonify({"detail": str(error)}), 404
    except (ValidationError, PydanticValidationError) as error:
        _rollback()
        body, status_code = _handle_service_error(error)
        return jsonify(body), status_code
    except Exception as error:  # pragma: no cover - defensive
        _rollback()
        return jsonify({"detail": str(error)}), 500
