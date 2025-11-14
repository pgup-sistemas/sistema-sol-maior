"""Middleware responsible for tenant context and correlation IDs."""

from __future__ import annotations

import uuid
from typing import Iterable

from flask import Flask, Response, abort, g, request, session
from flask_login import current_user
from sqlalchemy import text
from sqlalchemy.exc import InvalidRequestError

from solmaior_backend.config import Settings
from solmaior_backend.core import context
from solmaior_backend.extensions import db


def _is_optional_path(path: str, optional_paths: Iterable[str]) -> bool:
    normalized = path.rstrip("/") or "/"
    for candidate in optional_paths:
        candidate_normalized = candidate.rstrip("/") or "/"
        if normalized == candidate_normalized or normalized.startswith(candidate_normalized + "/"):
            return True
    return False


def register_request_context(app: Flask, settings: Settings) -> None:
    optional_paths = settings.tenant_optional_paths_list

    @app.before_request
    def inject_context() -> None:
        correlation_id = request.headers.get(settings.correlation_header) or str(uuid.uuid4())
        context.set_correlation_id(correlation_id)

        school_id = request.headers.get(settings.tenant_header_school_id)
        tenant_code = request.headers.get(settings.tenant_header_code)

        # For authenticated users, also check session for tenant context
        if not school_id and hasattr(current_user, 'is_authenticated') and current_user.is_authenticated:
            school_id = session.get('school_id')
        if not tenant_code and hasattr(current_user, 'is_authenticated') and current_user.is_authenticated:
            tenant_code = session.get('tenant_code')

        # For API endpoints with JWT authentication, tenant context is established via token
        is_api_with_auth = request.path.startswith('/api/') and request.headers.get('Authorization')
        is_authenticated = hasattr(current_user, 'is_authenticated') and current_user.is_authenticated
        if not _is_optional_path(request.path, optional_paths) and (is_api_with_auth or is_authenticated):
            if not school_id:
                abort(400, description="school_id header missing")
            if not tenant_code:
                abort(400, description="tenant_code header missing")

        context.set_school_context(school_id, tenant_code)

        bind = None
        try:
            bind = db.session.get_bind()
        except InvalidRequestError:
            bind = None

        if bind and bind.dialect.name == "postgresql":
            if school_id:
                db.session.execute(text("SET LOCAL solmaior.school_id = :school_id"), {"school_id": school_id})
            if tenant_code:
                db.session.execute(text("SET LOCAL solmaior.tenant_code = :tenant_code"), {"tenant_code": tenant_code})

        g.correlation_id = correlation_id
        g.school_id = school_id
        g.tenant_code = tenant_code

    @app.after_request
    def enrich_response(response: Response) -> Response:
        correlation_id = context.get_correlation_id()
        if correlation_id:
            response.headers[settings.correlation_header] = correlation_id
        return response

    @app.teardown_request
    def clear(exc: Exception | None) -> None:  # pragma: no cover - teardown
        context.clear_context()
