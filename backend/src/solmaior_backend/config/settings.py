"""Application settings following SolMaior SPEC."""

from __future__ import annotations

from functools import lru_cache
from typing import List
import os

from pydantic import AnyUrl, Field, BaseModel

try:  # pragma: no cover - optional dependency shim
    from pydantic_settings import BaseSettings
except ModuleNotFoundError:  # pragma: no cover - fallback for test environments
    class BaseSettings(BaseModel):  # type: ignore[no-redef]
        model_config = {"validate_assignment": True}

        def __init__(self, **data):
            env_data = {}
            for name, field in self.model_fields.items():
                if name in data:
                    continue
                env_key = (field.alias or name).upper()
                if env_key in os.environ:
                    env_data[name] = os.environ[env_key]
                elif (field.alias or name) in os.environ:
                    env_data[name] = os.environ[field.alias or name]
            merged = {**env_data, **data}
            super().__init__(**merged)


class Settings(BaseSettings):
    env: str = Field(default="development", description="Application environment")

    # Database / Tenancy
    database_url: AnyUrl = Field(..., description="PostgreSQL connection string")
    database_schema: str = Field(default="public", description="Shared schema name")
    alembic_config: str = Field(default="backend/alembic.ini", description="Path to Alembic config")

    # Redis / Cache
    redis_url: AnyUrl | None = Field(default=None, description="Redis connection string")
    cache_type: str = Field(default="SimpleCache", description="Cache backend type")
    cache_default_timeout: int = Field(default=300, description="Default cache timeout in seconds")

    # Security & Auth
    jwt_secret_key: str = Field(..., description="Secret key for JWT signing")
    jwt_refresh_secret_key: str = Field(..., description="Secret key for refresh tokens")
    jwt_algorithm: str = Field(default="HS256", description="JWT signing algorithm")
    access_token_expiry_minutes: int = Field(default=30, description="Access token expiry in minutes")
    refresh_token_expiry_minutes: int = Field(default=60 * 24 * 7, description="Refresh token expiry in minutes")

    bcrypt_rounds: int = Field(default=12, description="bcrypt hashing rounds")

    # Flask
    flask_secret_key: str = Field(..., description="Flask secret key for sessions")
    cors_origins: str = Field(default="*", description="Comma-separated CORS origins")
    cors_supports_credentials: bool = Field(default=True, description="Allow credentials in CORS")
    cors_allow_headers: str = Field(
        default="Authorization,Content-Type,X-Correlation-ID,X-Tenant-Code,X-School-Id",
        description="Comma-separated list of allowed CORS headers",
    )
    rate_limit_default: str = Field(default="100000 per hour", description="Default rate limit")
    tenant_header_school_id: str = Field(default="X-School-Id", description="HTTP header carrying school ID")
    tenant_header_code: str = Field(default="X-Tenant-Code", description="HTTP header carrying tenant code")
    correlation_header: str = Field(default="X-Correlation-ID", description="HTTP header for correlation ID")
    healthcheck_path: str = Field(default="/healthz", description="Healthcheck endpoint path")
    metrics_path: str = Field(default="/metrics", description="Prometheus metrics endpoint path")
    service_name: str = Field(default="solmaior-backend", description="Service identifier for logs")
    tenant_optional_paths: str = Field(
        default="/healthz,/metrics,/auth/login,/auth/refresh,/auth/register,/auth/forgot-password,/auth/reset-password,/docs,/,,/sobre,/cursos,/professores,/recitais,/biblioteca,/contato,/static,/certificates/",
        description="Comma-separated paths where tenant context is optional",
    )

    # Celery / Tasks
    celery_broker_url: AnyUrl | None = Field(default=None, description="Celery broker URL (defaults to Redis)")
    celery_result_backend: AnyUrl | None = Field(default=None, description="Celery result backend URL")
    celery_task_default_queue: str = Field(default="default", description="Default Celery queue")
    celery_timezone: str = Field(default="America/Sao_Paulo", description="Celery timezone")
    celery_enable_utc: bool = Field(default=True, description="Enable UTC in Celery")
    celery_task_serializer: str = Field(default="json", description="Task serializer")
    celery_accept_content: str = Field(default="json", description="Comma-separated accepted content types")
    celery_visibility_timeout: int = Field(default=3600, description="Redis visibility timeout in seconds")
    celery_worker_max_tasks_per_child: int = Field(default=1000, description="Max tasks per Celery worker child")
    celery_beat_asaas_reconciliation_cron: str = Field(
        default="0 * * * *",
        description="Cron schedule for Asaas hourly status check task",
    )
    celery_beat_heartbeat_interval: int = Field(
        default=60,
        description="Interval in seconds for internal heartbeat task",
    )

    # Observability
    sentry_dsn: str | None = Field(default=None, description="Sentry DSN")
    sentry_environment: str = Field(default="development", description="Sentry environment")
    sentry_traces_sample_rate: float = Field(default=0.1, description="Sentry traces sample rate")
    prometheus_multiproc_dir: str | None = Field(default=None, description="Prometheus multi-process directory")
    log_level: str = Field(default="INFO", description="Log level")
    prometheus_namespace: str = Field(default="solmaior", description="Prometheus metrics namespace")
    health_check_enabled: bool = Field(default=True, description="Enable health check endpoint")
    metrics_enabled: bool = Field(default=True, description="Enable Prometheus metrics")

    # Integrations placeholders
    aws_region: str = Field(default="sa-east-1", description="AWS region")
    aws_s3_bucket: str = Field(default="", description="S3 bucket name")
    aws_ses_sender: str = Field(default="", description="SES sender email")
    asaas_api_key: str = Field(default="", description="Asaas API key")
    stripe_api_key: str = Field(default="", description="Stripe API key")

    # Additional fields from .env that need to be allowed
    jwt_access_token_expires: str | None = None
    jwt_refresh_token_expires: str | None = None
    flask_app: str | None = None
    flask_env: str | None = None
    flask_debug: str | None = None
    upload_folder: str | None = None
    max_upload_size_mb: str | None = None
    sql_echo: str | None = None
    debug_tb_enabled: str | None = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "allow"  # Allow extra fields from .env

    @staticmethod
    def _split_csv(value: str) -> List[str]:
        return [item.strip() for item in value.split(",") if item and item.strip()]

    @property
    def cors_origins_list(self) -> List[str]:
        return self._split_csv(self.cors_origins)

    @property
    def cors_allow_headers_list(self) -> List[str]:
        return self._split_csv(self.cors_allow_headers)

    @property
    def tenant_optional_paths_list(self) -> List[str]:
        return self._split_csv(self.tenant_optional_paths)

    @property
    def celery_accept_content_list(self) -> List[str]:
        return self._split_csv(self.celery_accept_content) or ["json"]

    @property
    def celery_broker(self) -> str:
        return str(self.celery_broker_url or self.redis_url)

    @property
    def celery_backend(self) -> str:
        return str(self.celery_result_backend or self.redis_url)


@lru_cache
def get_settings() -> Settings:
    return Settings()
