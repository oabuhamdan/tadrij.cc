"""Migrations: one head, named by UTC timestamp and slug, reversible, matching the models."""

import re
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.engine import make_url

from app.core.db import Base
from app.core.db_admin import recreate_database
from app.core.discovery import discover_models
from tests.conftest import BACKEND_DIR, TEST_DB_PREFIX, alembic_config, throwaway_database_url

VERSIONS = BACKEND_DIR / "migrations" / "versions"


@pytest.fixture
def scratch_engine() -> Iterator[tuple[str, Engine]]:
    """An empty `masar_test_<n>_migrations` database for the round trip."""
    url = make_url(throwaway_database_url())
    scratch = url.set(database=f"{url.database}_migrations").render_as_string(hide_password=False)
    recreate_database(scratch, require_prefix=TEST_DB_PREFIX)
    engine = create_engine(scratch)
    yield scratch, engine
    engine.dispose()


def test_there_is_exactly_one_head() -> None:
    script = ScriptDirectory.from_config(alembic_config(throwaway_database_url()))
    assert len(script.get_heads()) == 1


def test_migration_files_are_named_by_utc_timestamp_and_slug() -> None:
    names = [path.name for path in VERSIONS.glob("*.py")]
    assert names
    for name in names:
        assert re.fullmatch(r"\d{12}_[a-z0-9-]+\.py", name), name


def test_migrations_upgrade_downgrade_and_upgrade_again(
    scratch_engine: tuple[str, Engine],
) -> None:
    url, engine = scratch_engine
    config = alembic_config(url)
    command.upgrade(config, "head")
    assert inspect(engine).has_table("rate_limit_counter")
    command.downgrade(config, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]
    command.upgrade(config, "head")
    assert inspect(engine).has_table("rate_limit_counter")


def test_the_migrated_schema_matches_the_models(engine: Engine) -> None:
    discover_models()
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        assert compare_metadata(context, Base.metadata) == []


def test_rate_limit_counter_has_the_specified_keys(engine: Engine) -> None:
    schema = inspect(engine)
    pk = schema.get_pk_constraint("rate_limit_counter")
    assert pk["name"] == "pk_rate_limit_counter"
    assert pk["constrained_columns"] == ["bucket", "client_key", "window_start"]
    checks = schema.get_check_constraints("rate_limit_counter")
    assert [check["name"] for check in checks] == ["ck_rate_limit_counter_hits_non_negative"]
    indexes = schema.get_indexes("rate_limit_counter")
    assert [(ix["name"], ix["column_names"]) for ix in indexes] == [
        ("ix_rate_limit_counter_window_start", ["window_start"])
    ]
