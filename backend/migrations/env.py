"""Alembic environment configuration for SolMaior."""

from __future__ import annotations

import logging
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

from solmaior_backend.config import get_settings
from solmaior_backend.db.base import Base

# Ensure models are imported so metadata is populated
import solmaior_backend.db.models.core  # noqa: F401

logger = logging.getLogger(__name__)

config = context.config

# Alembic defaults to looking for migrations/alembic.ini, but our project keeps it at backend/alembic.ini.
# Try the provided path first, then fall back to the project-level file if necessary.
if config.config_file_name and os.path.exists(config.config_file_name):
    fileConfig(config.config_file_name)
else:
    fallback_ini = os.path.join(os.path.dirname(__file__), "..", "alembic.ini")
    if os.path.exists(fallback_ini):
        fileConfig(os.path.abspath(fallback_ini))
    else:
        logger.warning("Alembic config file not found; continuing without logging configuration")

settings = get_settings()
database_url = str(settings.database_url).replace("%", "%%")
config.set_main_option("sqlalchemy.url", database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    context.configure(
        url=str(settings.database_url),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        include_schemas=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        if connection.dialect.name.startswith("postgres"):
            connection.execute(text("SET search_path TO public"))
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            include_schemas=True,
        )

        with context.begin_transaction():
            context.run_migrations()


def main() -> None:  # pragma: no cover - Alembic entrypoint
    if context.is_offline_mode():
        run_migrations_offline()
    else:
        run_migrations_online()


if __name__ == "__main__":  # pragma: no cover - script execution
    main()
