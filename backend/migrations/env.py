"""Alembic environment: every discovered model, the URL from settings unless a test passes one."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.db import Base
from app.core.discovery import discover_models
from app.core.settings import get_settings

if context.config.config_file_name is not None and not context.config.attributes.get("quiet"):
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

discover_models()
target_metadata = Base.metadata


def _url() -> str:
    return context.config.get_main_option("sqlalchemy.url") or get_settings().database_url


def run_migrations_online() -> None:
    """Run the migrations in one transaction on the configured database."""
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations_online()
