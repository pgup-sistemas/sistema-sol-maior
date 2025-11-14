"""Domain-specific service exceptions."""

from __future__ import annotations


class ServiceError(Exception):
    """Base class for service-layer errors."""


class NotFoundError(ServiceError):
    """Raised when an entity cannot be located within the tenant scope."""


class ValidationError(ServiceError):
    """Raised when business rules or input validation fail."""
