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
    """An empty `tadrij_test_<n>_migrations` database for the round trip."""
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
    backups = {
        "trainers_specialty_backup",
        "paths_cover_kind_backup",
        "courses_cover_kind_backup",
        "onboarding_goal_backup",
    }
    return not (type_ == "table" and name in backups)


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


COVERS_REVISION = "202612011200_covers"


def _insert_course(engine: Engine, slug: str, cover_kind: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO courses (slug, title_ar, title_en, summary_ar, summary_en, about_ar,"
                " about_en, trainer_id, cover_kind, created_at, updated_at)"
                " SELECT :slug, 'م', 'C', 'م', 'S', 'م', 'A', min(id), :cover, now(), now()"
                " FROM trainers"
            ),
            {"slug": slug, "cover": cover_kind},
        )


def _cover_kinds(engine: Engine, table: str) -> dict[str, str]:
    with engine.connect() as connection:
        rows = connection.execute(text(f"SELECT slug, cover_kind FROM {table}"))
        return {slug: kind for slug, kind in rows}


def test_the_covers_migration_empties_covers_and_restores_every_kind_on_downgrade(
    scratch_engine: tuple[str, Engine],
) -> None:
    url, engine = scratch_engine
    config = alembic_config(url)
    command.upgrade(config, FIELDS_REVISION)
    _insert_trainer_after_fields(engine)
    kinds = {"p-web": "web", "p-bi": "bi", "p-deploy": "deploy"}
    for slug, kind in kinds.items():
        _insert_path_after_fields(engine, slug, kind)
    course_kinds = {"c-git": "git", "c-node": "node"}
    for slug, kind in course_kinds.items():
        _insert_course(engine, slug, kind)

    command.upgrade(config, COVERS_REVISION)
    schema = inspect(engine)
    for table in ("paths", "courses"):
        columns = {c["name"]: c for c in schema.get_columns(table)}
        assert "cover_kind" not in columns
        assert columns["cover_url"]["nullable"]
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM paths WHERE cover_url IS NULL")) == 3
        assert connection.scalar(text("SELECT count(*) FROM courses WHERE cover_url IS NULL")) == 2

    command.downgrade(config, FIELDS_REVISION)
    schema = inspect(engine)
    assert not schema.has_table("paths_cover_kind_backup")
    assert not schema.has_table("courses_cover_kind_backup")
    assert _cover_kinds(engine, "paths") == kinds
    assert _cover_kinds(engine, "courses") == course_kinds

    command.upgrade(config, "head")


def _insert_trainer_after_fields(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO trainers (slug, name_ar, name_en, created_at, role_ar, role_en,"
                " field_id) SELECT 't-one', 'م', 'M', now(), 'م', 'T', min(id) FROM fields"
            )
        )


def _insert_path_after_fields(engine: Engine, slug: str, cover_kind: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO paths (slug, title_ar, title_en, summary_ar, summary_en, status,"
                " cover_kind, field_id, created_at, updated_at)"
                " SELECT :slug, 'م', 'P', 'م', 'S', 'draft', :cover, min(id), now(), now()"
                " FROM fields"
            ),
            {"slug": slug, "cover": cover_kind},
        )


GOAL_PATH_REVISION = "202612011300_goal_path"


def _insert_path_after_covers(engine: Engine, slug: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO paths (slug, title_ar, title_en, summary_ar, summary_en, status,"
                " field_id, created_at, updated_at)"
                " SELECT :slug, 'م', 'P', 'م', 'S', 'draft', min(id), now(), now()"
                " FROM fields"
            ),
            {"slug": slug},
        )


def _insert_answer(engine: Engine, email: str, goal: str | None) -> int:
    with engine.begin() as connection:
        account_id = connection.scalar(
            text(
                "INSERT INTO account (email, display_name, password_hash, created_at) VALUES"
                " (:email, 'N', 'x', now()) RETURNING id"
            ),
            {"email": email},
        )
        connection.execute(
            text(
                "INSERT INTO onboarding_answer (account_id, goal, depth, skipped, completed_at,"
                " updated_at) VALUES (:id, :goal, 1, false, now(), now())"
            ),
            {"id": account_id, "goal": goal},
        )
    assert isinstance(account_id, int)
    return account_id


def _answer_values(engine: Engine, column: str) -> dict[int, object]:
    with engine.connect() as connection:
        rows = connection.execute(text(f"SELECT account_id, {column} FROM onboarding_answer"))
        return {account_id: value for account_id, value in rows}


def test_the_goal_migration_turns_goals_into_paths_and_restores_every_goal_on_downgrade(
    scratch_engine: tuple[str, Engine],
) -> None:
    url, engine = scratch_engine
    config = alembic_config(url)
    command.upgrade(config, COVERS_REVISION)
    for slug in ("web-development", "data-analysis", "mobile-development"):
        _insert_path_after_covers(engine, slug)
    goals = ("web", "data", "mobile", "ui", "cloud", "unsure", None)
    accounts = {
        goal: _insert_answer(engine, f"goal-{goal}@example.com".lower(), goal) for goal in goals
    }

    command.upgrade(config, GOAL_PATH_REVISION)
    schema = inspect(engine)
    assert "goal" not in {c["name"] for c in schema.get_columns("onboarding_answer")}
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT a.account_id, p.slug FROM onboarding_answer a"
                " JOIN paths p ON p.id = a.goal_path_id"
            )
        )
        slugs = {account_id: slug for account_id, slug in rows}
    assert slugs == {
        accounts["web"]: "web-development",
        accounts["data"]: "data-analysis",
        accounts["mobile"]: "mobile-development",
    }
    assert len(_answer_values(engine, "goal_path_id")) == len(goals)

    command.downgrade(config, COVERS_REVISION)
    assert not inspect(engine).has_table("onboarding_goal_backup")
    assert _answer_values(engine, "goal") == {accounts[goal]: goal for goal in goals}

    command.upgrade(config, "head")


AI_PATHS_REVISION = "202612051000_ai_paths"
AI_PATHS_FULL_REVISION = "202612081930_ai_paths_full"


def _insert_item_28_data(engine: Engine) -> None:
    """An admin, a draft path, an old create-only token and its `created` audit row."""
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO account (email, display_name, password_hash, created_at)"
                " VALUES ('a@example.test', 'A', 'x', now())"
            )
        )
        connection.execute(_PATH_INSERT_AFTER_AI_PATHS)
        connection.execute(
            text(
                "INSERT INTO ai_token (admin_account_id, label, token_hash, token_prefix, scope,"
                " created_at, expires_at) SELECT id, 'old', repeat('b', 64), 'tdj_oldx',"
                " 'paths:create', now(), now() + interval '1 day' FROM account"
            )
        )
        connection.execute(
            text(
                "INSERT INTO ai_path_call (token_id, path_id, tool, outcome, created_at)"
                " SELECT t.id, p.id, 'create_path', 'created', now() FROM ai_token t, paths p"
            )
        )


_PATH_INSERT_AFTER_AI_PATHS = text(
    "INSERT INTO paths (slug, title_ar, title_en, summary_ar, summary_en, status, field_id,"
    " created_at, updated_at) SELECT 'ai-made', 'م', 'P', 'م', 'S', 'draft', min(id), now(), now()"
    " FROM fields"
)


def test_the_ai_paths_full_migration_keeps_old_tokens_and_backfills_reach_and_reverses(
    scratch_engine: tuple[str, Engine],
) -> None:
    url, engine = scratch_engine
    config = alembic_config(url)
    command.upgrade(config, AI_PATHS_REVISION)
    _insert_item_28_data(engine)

    command.upgrade(config, AI_PATHS_FULL_REVISION)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT scopes FROM ai_token")) == ["paths:create"]
        columns = {c["name"] for c in inspect(engine).get_columns("ai_token")}
        assert "scope" not in columns
        reach = connection.execute(
            text(
                "SELECT p.slug, c.token_id = t.id FROM ai_created_path c"
                " JOIN paths p ON p.id = c.path_id JOIN ai_token t ON true"
            )
        ).all()
        assert [tuple(row) for row in reach] == [("ai-made", True)]
        call = connection.execute(
            text("SELECT status_before, status_after, target FROM ai_path_call")
        ).one()
        assert tuple(call) == (None, None, None)

    with engine.begin() as connection:
        connection.execute(text("UPDATE ai_token SET scopes = ARRAY['paths:edit']::varchar[]"))
    command.downgrade(config, AI_PATHS_REVISION)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT scope FROM ai_token")) == "paths:create"
        assert connection.scalar(text("SELECT revoked_at IS NOT NULL FROM ai_token")) is True
        assert not inspect(engine).has_table("ai_created_path")
    command.upgrade(config, "head")


BEFORE_RESOURCE_LANGUAGE = "202612101900_ai_full_control"
RESOURCE_LANGUAGE_REVISION = "202612111200_resource_language"


def test_the_resource_language_migration_marks_linked_material_english_and_reverses(
    scratch_engine: tuple[str, Engine],
) -> None:
    url, engine = scratch_engine
    config = alembic_config(url)
    command.upgrade(config, BEFORE_RESOURCE_LANGUAGE)
    with engine.begin() as connection:
        connection.execute(_PATH_INSERT_AFTER_AI_PATHS)
        connection.execute(
            text(
                "INSERT INTO topics (path_id, slug, title_ar, title_en, short_title_ar,"
                " short_title_en, step, step_position) SELECT id, 't', 'م', 'T', 'م', 'T', 1, 1"
                " FROM paths"
            )
        )
        connection.execute(
            text(
                "INSERT INTO topic_levels (topic_id, depth, summary_ar, summary_en, hours)"
                " SELECT id, 1, 'م', 'S', 1 FROM topics"
            )
        )
        connection.execute(
            text(
                "INSERT INTO resources (level_id, position, kind, title_ar, title_en, url)"
                " SELECT id, p, k, 'م', 'R', CASE WHEN k = 'project' THEN NULL"
                " ELSE 'https://example.com/' || p END"
                " FROM topic_levels, (VALUES (1, 'article'), (2, 'project')) AS v(p, k)"
            )
        )

    command.upgrade(config, RESOURCE_LANGUAGE_REVISION)
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT kind, language FROM resources ORDER BY position"))
        assert [tuple(row) for row in rows] == [("article", "en"), ("project", "ar")]

    command.downgrade(config, BEFORE_RESOURCE_LANGUAGE)
    assert "language" not in {c["name"] for c in inspect(engine).get_columns("resources")}
    command.upgrade(config, "head")
