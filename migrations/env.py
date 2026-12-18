"""Alembic migration environment for YechuFraud.

Programmatic startup passes an explicit database URL through
``config.attributes["database_url_override"]``. CLI use falls back to the
``DATABASE_URL`` environment variable, then to ``alembic.ini``.
"""

from __future__ import annotations

import os
from logging.config import fileConfig
from pathlib import Path
import sys

from alembic import context
from sqlalchemy import engine_from_config, pool

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.database.models import Base  # noqa: E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url() -> str:
    """Resolve the migration target URL without logging credentials."""

    override = config.attributes.get("database_url_override")
    if override:
        return str(override)
    environment_url = os.getenv("DATABASE_URL")
    if environment_url:
        return environment_url
    configured_url = config.get_main_option("sqlalchemy.url")
    if configured_url:
        return configured_url
    raise RuntimeError("No database URL configured for Alembic.")


def run_migrations_offline() -> None:
    """Emit SQL without creating an engine."""

    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Apply migrations using a short-lived engine."""

    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_database_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
