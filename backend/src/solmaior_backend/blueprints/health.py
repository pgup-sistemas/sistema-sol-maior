"""Healthcheck endpoints."""

from __future__ import annotations

from typing import Any, Dict

from flask import Blueprint, current_app, jsonify

from solmaior_backend.config import Settings


def create_health_blueprint(settings: Settings) -> Blueprint:
    bp = Blueprint("health", __name__)

    @bp.route(settings.healthcheck_path, methods=["GET"])  # type: ignore[arg-type]
    def healthcheck() -> Any:
        payload: Dict[str, Any] = {
            "status": "ok",
            "service": settings.service_name,
            "environment": settings.env,
            "version": current_app.config.get("APP_VERSION"),
        }
        return jsonify(payload), 200

    return bp
