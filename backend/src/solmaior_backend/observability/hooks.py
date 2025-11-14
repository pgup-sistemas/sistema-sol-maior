"""Request lifecycle observability hooks."""

from __future__ import annotations

import time
from typing import Optional

from flask import Flask, Response, g, request
from werkzeug.exceptions import HTTPException

from solmaior_backend.core import context
from solmaior_backend.observability.metrics import (
    observe_request,
    record_school_request_end,
    record_school_request_start,
)


def _compute_duration(started_at: Optional[float]) -> float:
    if started_at is None:
        return 0.0
    return max(time.perf_counter() - started_at, 0.0)


def register_observability_hooks(app: Flask) -> None:
    @app.before_request
    def _start_observation() -> None:
        g.request_started_at = time.perf_counter()
        record_school_request_start(context.get_school_id())

    @app.after_request
    def _record_response(response: Response) -> Response:
        duration = _compute_duration(getattr(g, "request_started_at", None))
        endpoint = request.endpoint or request.path
        observe_request(
            request.method,
            endpoint,
            response.status_code,
            duration,
            context.get_school_id(),
        )
        g.observability_recorded = True
        return response

    @app.teardown_request
    def _teardown_observation(exc: BaseException | None) -> None:
        if exc and not getattr(g, "observability_recorded", False):
            status_code = exc.code if isinstance(exc, HTTPException) else 500
            duration = _compute_duration(getattr(g, "request_started_at", None))
            endpoint = request.endpoint or request.path
            observe_request(
                request.method,
                endpoint,
                status_code,
                duration,
                context.get_school_id(),
            )
        record_school_request_end(context.get_school_id())
