"""Shared helpers for tenant-scoped services."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from solmaior_backend.core import context
from solmaior_backend.extensions import db

from .exceptions import ServiceError, ValidationError


class TenantService:
    """Base service enforcing tenant scoping for multi-tenant operations."""

    def __init__(self, session: Session | None = None) -> None:
        self.session: Session = session or db.session

    def _current_school_id(self) -> uuid.UUID:
        school_id = context.get_school_id()
        if not school_id:
            raise ServiceError("Tenant context is not set in the current request")
        try:
            return uuid.UUID(str(school_id))
        except ValueError as exc:
            raise ValidationError("Invalid school_id in tenant context") from exc

    @staticmethod
    def _normalize_uuid(value: Any, field_name: str) -> uuid.UUID:
        if isinstance(value, uuid.UUID):
            return value
        try:
            return uuid.UUID(str(value))
        except (ValueError, TypeError) as exc:
            raise ValidationError(f"Invalid UUID provided for {field_name}") from exc
