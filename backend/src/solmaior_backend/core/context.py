"""Request-scoped context helpers for SolMaior."""

from __future__ import annotations

import contextvars
from typing import Optional

from structlog import contextvars as structlog_contextvars

_correlation_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "correlation_id", default=None
)
_school_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "school_id", default=None
)
_tenant_code: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "tenant_code", default=None
)
_user_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("user_id", default=None)


def set_correlation_id(value: str) -> None:
    """Store the request correlation identifier."""
    _correlation_id.set(value)
    structlog_contextvars.bind_contextvars(correlation_id=value)


def get_correlation_id() -> Optional[str]:
    return _correlation_id.get()


def set_school_context(school_id: Optional[str], tenant_code: Optional[str]) -> None:
    _school_id.set(school_id)
    _tenant_code.set(tenant_code)
    if school_id is not None:
        structlog_contextvars.bind_contextvars(school_id=school_id)
    if tenant_code is not None:
        structlog_contextvars.bind_contextvars(tenant_code=tenant_code)


def get_school_id() -> Optional[str]:
    return _school_id.get()


def get_tenant_code() -> Optional[str]:
    return _tenant_code.get()


def set_user_id(user_id: Optional[str]) -> None:
    _user_id.set(user_id)
    if user_id is not None:
        structlog_contextvars.bind_contextvars(user_id=user_id)


def get_user_id() -> Optional[str]:
    return _user_id.get()


def clear_context() -> None:
    """Clear all context variables and structlog bindings."""
    structlog_contextvars.clear_contextvars()
    _correlation_id.set(None)
    _school_id.set(None)
    _tenant_code.set(None)
    _user_id.set(None)
