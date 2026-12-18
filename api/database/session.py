"""Database engine, schema migrations, and request sessions."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import Request
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from api.database.models import Base

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
MIGRATIONS_DIR = PROJECT_ROOT / "migrations"


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine with SQLite-safe local defaults."""

    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory bound to one engine."""

    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def run_migrations(database_url: str) -> None:
    """Apply Alembic migrations to the given database URL.

    The URL is passed programmatically so tests and containers use the same
    engine target as the application without leaking credentials to logs.
    """

    config = Config(str(ALEMBIC_INI))
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    config.attributes["database_url_override"] = database_url
    command.upgrade(config, "head")


def init_database(engine: Engine) -> None:
    """Upgrade the database schema to the latest Alembic revision."""

    run_migrations(engine.url.render_as_string(hide_password=False))


def check_database_connection(engine: Engine) -> bool:
    """Return whether a trivial database query succeeds."""

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield one database session per API request."""

    session_factory: sessionmaker[Session] = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


__all__ = [
    "ALEMBIC_INI",
    "Base",
    "MIGRATIONS_DIR",
    "build_engine",
    "build_session_factory",
    "check_database_connection",
    "get_db",
    "init_database",
    "run_migrations",
]