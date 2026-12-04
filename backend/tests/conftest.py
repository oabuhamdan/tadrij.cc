"""Test harness: a throw-away database per run, a rolled-back transaction per test.

`make check-backend SLOT=<n>` sets `TEST_DATABASE_URL` to `.../tadrij_test_<n>`; any other
database name is refused, so the dev database is never touched. The app clock is frozen at
the design's sample instant (ADR 0004).
"""

import os
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.app_factory import create_app
from app.core.db import get_session
from app.core.db_admin import recreate_database
from app.core.discovery import discover_models
from app.core.seeding import run_seeds
from app.core.settings import Settings
from app.courses.models import CourseEnrollment, LessonCompletion
from app.fields.models import Field
from app.live.models import LiveRegistration
from app.onboarding.models import PathTarget

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_DB_ENV = "TEST_DATABASE_URL"
TEST_DB_PREFIX = "tadrij_test_"
FROZEN_NOW = "2026-10-20T17:00:00+03:00"
FROZEN_TZ = "Asia/Amman"

AppFactory = Callable[..., FastAPI]


def field_id(session: Session, slug: str = "software") -> int:
    """The id of a seeded field, for tests that insert paths and trainers directly."""
    return session.scalars(select(Field.id).where(Field.slug == slug)).one()


def throwaway_database_url() -> str:
    """The run's database URL; refuses (UsageError) anything not named `tadrij_test_*`."""
    url = os.environ.get(TEST_DB_ENV, "")
    if not url:
        raise pytest.UsageError(f"{TEST_DB_ENV} is not set; run `make check-backend SLOT=<n>`")
    name = make_url(url).database or ""
    if not name.startswith(TEST_DB_PREFIX):
        raise pytest.UsageError(
            f"Refusing database {name!r}: tests only run on databases named {TEST_DB_PREFIX}*"
        )
    return url


def pytest_configure(config: pytest.Config) -> None:
    """Fail before collecting anything when the test database is not a throw-away one."""
    throwaway_database_url()


def alembic_config(url: str) -> Config:
    """Alembic pointed at `url`, quiet (no logging reconfiguration)."""
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    cfg.attributes["quiet"] = True
    return cfg


def make_settings(**overrides: Any) -> Settings:
    """Explicit test settings (never the developer's `.env`), with the clock frozen."""
    values: dict[str, Any] = {
        "app_env": "test",
        "database_url": throwaway_database_url(),
        "secret_key": "test-secret-key-that-is-long-enough-0123456789",
        "app_now": FROZEN_NOW,
        "app_tz": FROZEN_TZ,
        "cors_origins": "http://127.0.0.1:5301",
        "media_base_url": "https://picsum.photos",
        "media_allowed_hosts": "www.youtube-nocookie.com,player.vimeo.com",
        # Counters commit for real and the clock is frozen, so a run's writes by the same demo
        # account would add up; tests/test_account_limit.py sets its own small limit.
        "rate_limit_account_writes_per_minute": 1000,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """Recreate the slot's database, migrate it to head and seed it once per run."""
    url = throwaway_database_url()
    recreate_database(url, require_prefix=TEST_DB_PREFIX)
    command.upgrade(alembic_config(url), "head")
    discover_models()
    engine = create_engine(url)
    run_seeds(engine)
    engine.dispose()
    yield url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    """One engine for the whole run."""
    test_engine = create_engine(database_url)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def connection(engine: Engine) -> Iterator[Connection]:
    """A connection inside an outer transaction that is rolled back after the test."""
    with engine.connect() as conn:
        outer = conn.begin()
        try:
            yield conn
        finally:
            outer.rollback()


@pytest.fixture
def db_session(connection: Connection) -> Iterator[Session]:
    """A session whose commits become savepoints of the test's outer transaction."""
    session = Session(connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    yield session
    session.close()


@pytest.fixture
def no_seeded_targets(db_session: Session) -> None:
    """Start from accounts with no saved target (the demo seed of item 7 adds one)."""
    db_session.execute(delete(PathTarget))
    db_session.flush()


@pytest.fixture
def no_seeded_tracking(db_session: Session) -> None:
    """Start from accounts tracking nothing (the demo seed of `my_courses` adds some)."""
    db_session.execute(delete(LessonCompletion))
    db_session.execute(delete(CourseEnrollment))
    db_session.flush()


@pytest.fixture
def no_seeded_registrations(db_session: Session) -> None:
    """Start from no live registrations (the demo seed of `my_live` registers the demo student)."""
    db_session.execute(delete(LiveRegistration))
    db_session.flush()


@pytest.fixture
def app_factory(db_session: Session) -> AppFactory:
    """Build an app on the test transaction: `app_factory(extra_routers=[...], **settings)`."""

    def build(extra_routers: Sequence[APIRouter] = (), **overrides: Any) -> FastAPI:
        app = create_app(make_settings(**overrides), extra_routers=extra_routers)

        def session_in_test_transaction() -> Iterator[Session]:
            try:
                yield db_session
                db_session.commit()
            except Exception:
                db_session.rollback()
                raise

        app.dependency_overrides[get_session] = session_in_test_transaction
        return app

    return build


@pytest.fixture
def client(app_factory: AppFactory) -> Iterator[TestClient]:
    """A client of the app with default test settings and no extra routes."""
    with client_for(app_factory()) as test_client:
        yield test_client


TEST_ORIGIN = "https://testserver"


def client_for(app: FastAPI, client: tuple[str, int] = ("testclient", 50000)) -> TestClient:
    """A client that turns unhandled errors into responses, as a real server would.

    It talks https, so the `Secure` CSRF cookie is sent back, from the given client address.
    """
    return TestClient(app, base_url=TEST_ORIGIN, raise_server_exceptions=False, client=client)


def with_csrf(client: TestClient) -> TestClient:
    """`client` holding a CSRF cookie and sending its token on every request.

    Like the frontend client, it sends the cookie's current token, so signing in or out (which
    issues a new token, SEC-02) keeps working; a test that removes the header stays without it.
    """
    default = client.get("/api/csrf").json()["token"]
    client.headers["X-CSRF-Token"] = default

    def follow_cookie(request: Any) -> None:
        tokens = [c.value for c in client.cookies.jar if c.name == "tadrij_csrf"]
        if tokens and request.headers.get("x-csrf-token") == default:
            request.headers["X-CSRF-Token"] = tokens[-1]

    client.event_hooks["request"].append(follow_cookie)
    return client


# Fixtures of the account-email tests; imported last because that module imports this one.
from tests.account_email_support import browser, fresh_buckets  # noqa: E402, F401
