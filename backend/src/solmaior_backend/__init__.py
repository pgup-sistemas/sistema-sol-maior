"""SolMaior backend application factory."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from typing import Any
import os

from flask import Flask

try:
    import sentry_sdk
    from sentry_sdk.integrations.flask import FlaskIntegration
except ModuleNotFoundError:  # pragma: no cover - fallback for missing optional dependency
    sentry_sdk = None  # type: ignore[assignment]
    FlaskIntegration = None  # type: ignore[assignment]

from .config import Settings, get_settings
from .extensions import cache, compress, cors, csrf, db, limiter, login_manager, migrate
from .logging.config import configure_logging
from .middleware.request_context import register_request_context
from .observability.hooks import register_observability_hooks
from .services.background_tasks import init_background_tasks
from solmaior_backend.blueprints import auth_views, calendar_views, certificates_views, create_health_blueprint, create_metrics_blueprint, dashboard_views, subscription_views, invoice_views, waitlist_views, renewal_views, lessons_views, recitals_views, materials_views, reports_views, reschedule_views, students_views, portal_management
from solmaior_backend.blueprints.student_portal import student_portal
from solmaior_backend.blueprints.notifications import notifications
from solmaior_backend.api import api_bp
from solmaior_backend.api.admin import admin_bp
from solmaior_backend.api.auth import auth_bp
from solmaior_backend.api.core_entities import core_bp
from solmaior_backend.core import context
# TODO: enable pedagogical blueprint once models are complete
# from solmaior_backend.api.pedagogical import pedagogical_bp
from solmaior_backend.middleware.tenant import TenantMiddleware, TenantQueryFilter
from .tasks.celery_app import init_celery

try:
    __version__ = version("solmaior-backend")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"


def before_send(event, hint):
    """Filter sensitive data from Sentry events."""
    # Remove sensitive fields from request data
    if 'request' in event and 'data' in event['request']:
        sensitive_fields = ['password', 'token', 'secret', 'key', 'cpf', 'pix_key']
        if isinstance(event['request']['data'], dict):
            for field in sensitive_fields:
                if field in event['request']['data']:
                    event['request']['data'][field] = '[FILTERED]'

    return event


def register_tenant_context(app: Flask, settings: Settings) -> None:
    """Register global tenant context injection middleware."""
    from solmaior_backend.extensions import db

    tenant_middleware = TenantMiddleware(lambda: db.session)

    @app.after_request
    def enrich_response(response):
        correlation_id = context.get_correlation_id()
        if correlation_id:
            response.headers[settings.correlation_header] = correlation_id
        return response

    @app.teardown_request
    def clear_context(_exc):  # pragma: no cover - teardown
        context.clear_context()

    @app.before_request
    def inject_tenant_context():
        tenant_id = tenant_middleware.extract_tenant_from_request()
        if tenant_id:
            g.current_tenant_id = tenant_id
            # Enable query filtering for this session
            TenantQueryFilter.enable_filtering(db.session, tenant_id)


def create_app(**flask_overrides: Any) -> Flask:
    """Application factory following SolMaior SPEC requirements."""
    settings = get_settings()

    if settings.prometheus_multiproc_dir:
        os.environ.setdefault("PROMETHEUS_MULTIPROC_DIR", settings.prometheus_multiproc_dir)

    # Import metrics after configuring multiprocess directory to avoid registry conflicts
    from solmaior_backend.observability import metrics  # noqa: F401

    configure_logging(settings)

    if settings.sentry_dsn and sentry_sdk is not None and sentry_sdk.Hub.current.client is None:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            integrations=[FlaskIntegration()],
            environment=settings.sentry_environment,
            traces_sample_rate=settings.sentry_traces_sample_rate,
            send_default_pii=False,
            server_name=settings.service_name,
            release=__version__,
            before_send=before_send,
        )

    app = Flask(__name__, **flask_overrides)
    engine_options = {}
    if not str(settings.database_url).startswith("sqlite"):
        engine_options["pool_pre_ping"] = True

    app.config.update(
        ENV=settings.env,
        SQLALCHEMY_DATABASE_URI=str(settings.database_url),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS=engine_options,
        SECRET_KEY=settings.flask_secret_key,
        CACHE_TYPE=settings.cache_type,
        CACHE_DEFAULT_TIMEOUT=settings.cache_default_timeout,
        CACHE_REDIS_URL=str(settings.redis_url),
        RATELIMIT_HEADERS_ENABLED=True,
        JSON_SORT_KEYS=False,
        SERVICE_NAME=settings.service_name,
    )
    app.config["APP_VERSION"] = __version__

    register_extensions(app, settings)
    register_middlewares(app, settings)
    register_context_processors(app, settings)
    register_observability_hooks(app)
    register_blueprints(app, settings)
    register_error_handlers(app)

    celery_app = init_celery(app)
    app.extensions["celery"] = celery_app

    # Initialize background tasks
    init_background_tasks(app)

    app.logger.info("Application initialized", extra={"version": __version__})
    return app


def register_extensions(app: Flask, settings) -> None:
    origins = settings.cors_origins_list or ["*"]
    headers = settings.cors_allow_headers_list or ["Authorization", "Content-Type"]

    cors.init_app(
        app,
        resources={r"/*": {"origins": origins or ["*"]}},
        supports_credentials=settings.cors_supports_credentials,
        allow_headers=headers,
        expose_headers=[settings.correlation_header],
    )
    # Flask-Limiter 3.x no longer accepts default_limits via init_app; configure via app config / decorators.
    app.config.setdefault("RATELIMIT_DEFAULT", settings.rate_limit_default)
    # Use memory storage if Redis is not available
    if settings.redis_url:
        app.config.setdefault("RATELIMIT_STORAGE_URI", str(settings.redis_url))
    else:
        app.config.setdefault("RATELIMIT_STORAGE_URI", "memory://")
    # Disable rate limiting if Redis is not available
    if not settings.redis_url:
        limiter.enabled = False
    limiter.init_app(app)
    cache.init_app(app)
    csrf.init_app(app)
    compress.init_app(app)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth_views.login"
    login_manager.login_message_category = "warning"


def register_middlewares(app: Flask, settings: Settings) -> None:
    register_request_context(app, settings)
    register_tenant_context(app, settings)


def register_context_processors(app: Flask, settings: Settings) -> None:
    """Register Jinja2 context processors."""
    @app.context_processor
    def inject_csrf_token():
        """Inject CSRF token into all templates."""
        from flask_wtf.csrf import generate_csrf
        return dict(csrf_token=generate_csrf)

    @app.context_processor
    def inject_settings():
        """Expose Settings instance to templates."""
        return {"settings": settings}


def register_blueprints(app: Flask, settings: Settings) -> None:
    app.register_blueprint(create_health_blueprint(settings))
    app.register_blueprint(create_metrics_blueprint(settings))
    app.register_blueprint(auth_views)
    app.register_blueprint(calendar_views)
    app.register_blueprint(dashboard_views)
    app.register_blueprint(students_views)
    app.register_blueprint(subscription_views)
    app.register_blueprint(invoice_views)
    app.register_blueprint(waitlist_views)
    app.register_blueprint(renewal_views)
    app.register_blueprint(lessons_views)
    app.register_blueprint(recitals_views)
    app.register_blueprint(certificates_views)
    app.register_blueprint(materials_views)
    app.register_blueprint(reports_views)
    app.register_blueprint(reschedule_views.reschedule_bp)
    app.register_blueprint(student_portal)
    app.register_blueprint(notifications)
    app.register_blueprint(auth_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(portal_management)

    # Register public views for the landing page
    from solmaior_backend.blueprints.public_views import public_bp
    app.register_blueprint(public_bp)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(429)
    def handle_rate_limit(error):  # pragma: no cover - simple handler
        return {"detail": "Rate limit exceeded"}, 429


__all__ = ["create_app", "__version__"]
