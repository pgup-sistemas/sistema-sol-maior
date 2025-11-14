"""Prometheus metrics endpoint."""

from __future__ import annotations

from flask import Blueprint, Response

try:  # pragma: no cover - optional dependency shim
    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    CONTENT_TYPE_LATEST = "text/plain; charset=utf-8"

    def generate_latest():  # type: ignore
        return b"prometheus_client not installed"

from solmaior_backend.config import Settings


def create_metrics_blueprint(settings: Settings) -> Blueprint:
    bp = Blueprint("metrics", __name__)

    @bp.route(settings.metrics_path, methods=["GET"])  # type: ignore[arg-type]
    def metrics() -> Response:
        output = generate_latest()
        return Response(output, mimetype=CONTENT_TYPE_LATEST)

    return bp
