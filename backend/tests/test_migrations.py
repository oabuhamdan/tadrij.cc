"""Migrations: one head, named by UTC timestamp and slug, reversible, matching the models."""

import re
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, inspect, text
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


def _is_modelled(_object: object, name: str | None, type_: str, *_rest: object) -> bool:
    """The downgrade-only backup table is deliberately not a model."""
    return not (type_ == "table" and name == "trainers_specialty_backup")


def test_the_migrated_schema_matches_the_models(engine: Engine) -> None:
    discover_models()
    with engine.connect() as connection:
        context = MigrationContext.configure(
            connection, opts={"compare_type": True, "include_object": _is_modelled}
        )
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


PRE_FIELDS = "202611301200_admin_paths"
FIELDS_REVISION = "202611301300_fields"


def _insert_trainer(engine: Engine, slug: str, specialty: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO trainers (slug, name_ar, name_en, created_at, role_ar, role_en,"
                " specialty) VALUES (:slug, 'م', 'M', now(), 'م', 'T', :specialty)"
            ),
            {"slug": slug, "specialty": specialty},
        )


def _insert_path(engine: Engine, slug: str, cover_kind: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO paths (slug, title_ar, title_en, summary_ar, summary_en, status,"
                " cover_kind, created_at, updated_at)"
                " VALUES (:slug, 'م', 'P', 'م', 'S', 'draft', :cover, now(), now())"
            ),
            {"slug": slug, "cover": cover_kind},
        )


def _field_by_slug(engine: Engine, table: str) -> dict[str, str]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(f"SELECT t.slug, f.slug FROM {table} t JOIN fields f ON f.id = t.field_id")
        )
        return {slug: field for slug, field in rows}


def test_the_fields_migration_files_existing_paths_and_trainers_and_reverses(
    scratch_engine: tuple[str, Engine],
) -> None:
    url, engine = scratch_engine
    config = alembic_config(url)
    command.upgrade(config, PRE_FIELDS)
    for slug, specialty in (
        ("t-front", "frontend"),
        ("t-back", "backend"),
        ("t-data", "data"),
        ("t-ops", "devops"),
    ):
        _insert_trainer(engine, slug, specialty)
    for slug, cover in (
        ("data-analysis", "web"),
        ("p-sql", "sql"),
        ("p-bi", "bi"),
        ("p-web", "web"),
    ):
        _insert_path(engine, slug, cover)

    command.upgrade(config, FIELDS_REVISION)
    assert _field_by_slug(engine, "trainers") == {
        "t-front": "software",
        "t-back": "software",
        "t-data": "data",
        "t-ops": "software",
    }
    assert _field_by_slug(engine, "paths") == {
        "data-analysis": "data",
        "p-sql": "data",
        "p-bi": "data",
        "p-web": "software",
    }
    assert "specialty" not in {c["name"] for c in inspect(engine).get_columns("trainers")}

    command.downgrade(config, PRE_FIELDS)
    schema = inspect(engine)
    assert not schema.has_table("fields")
    assert not schema.has_table("trainers_specialty_backup")
    assert "field_id" not in {c["name"] for c in schema.get_columns("paths")}
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT slug, specialty FROM trainers"))
        assert {slug: specialty for slug, specialty in rows} == {
            "t-front": "frontend",
            "t-back": "backend",
            "t-data": "data",
            "t-ops": "devops",
        }

    command.upgrade(config, "head")
    assert _field_by_slug(engine, "paths")["p-sql"] == "data"
