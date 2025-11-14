"""Logging configuration aligned with SolMaior SPEC."""

from __future__ import annotations

import logging
from logging.config import dictConfig
from typing import Any, Dict

try:  # pragma: no cover - optional dependency shim
    import structlog  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    structlog = None  # type: ignore

try:  # pragma: no cover
    from pythonjsonlogger import jsonlogger  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class jsonlogger:  # type: ignore
        class JsonFormatter(logging.Formatter):
            pass

from solmaior_backend.config import Settings

SENSITIVE_FIELDS = {"password", "cpf", "credit_card", "pix_key"}


def _mask_sensitive(logger: Any, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    for field in list(event_dict.keys()):
        lowered = field.lower()
        if lowered in SENSITIVE_FIELDS and event_dict[field] is not None:
            event_dict[field] = "***masked***"
    return event_dict


def configure_logging(settings: Settings) -> None:
    """Configure structlog and stdlib logging for JSON output with correlation IDs."""
    timestamper = structlog.processors.TimeStamper(fmt="iso", key="timestamp") if structlog else None

    if structlog:
        structlog_processors = [
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            timestamper,
            _mask_sensitive,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.EventRenamer("message"),
        ]
    else:
        structlog_processors = []

    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "json": {
                    "()": jsonlogger.JsonFormatter,
                    "fmt": "%(asctime)s %(levelname)s %(name)s %(message)s",
                }
            },
            "handlers": {
                "default": {
                    "level": settings.log_level,
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                }
            },
            "root": {
                "handlers": ["default"],
                "level": settings.log_level,
            },
        }
    )

    if structlog:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.contextvars.merge_contextvars,
                timestamper,
                _mask_sensitive,
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

    logging.getLogger(__name__).info(
        "Logging configured",
        extra={
            "service": settings.service_name,
            "environment": settings.env,
        },
    )
