"""The real per-request session: commit, rollback, statement timeout, and logs without values.

Unlike the other tests, these use the app's own `get_session` and engine (no override), so
their writes really commit; the fixture deletes the probe rows before and after.
"""

import logging
import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select

from app.core.app_factory import create_app
from app.core.models import RateLimitCounter
from tests.conftest import client_for, make_settings
from tests.probes import REAL_SESSION_BUCKET, probe_router

EMAIL = "lina.haddad@example.org"


def _committed_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        query = select(func.count()).where(RateLimitCounter.bucket == REAL_SESSION_BUCKET)
        return connection.scalar(query.select_from(RateLimitCounter)) or 0


def _delete_probe_rows(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket == REAL_SESSION_BUCKET)
        )


@pytest.fixture
def real(engine: Engine) -> Iterator[TestClient]:
    """A client of an app on its real session dependency and engine."""
    _delete_probe_rows(engine)
    app = create_app(make_settings(), extra_routers=[probe_router])
    with client_for(app) as client:
        yield client
    app.state.engine.dispose()
    app.state.probe_engine.dispose()
    _delete_probe_rows(engine)


def test_a_successful_request_commits_its_writes(real: TestClient, engine: Engine) -> None:
    assert real.get("/api/probe/session/write").status_code == 200
    assert _committed_rows(engine) == 1


def test_a_failing_request_rolls_its_writes_back(real: TestClient, engine: Engine) -> None:
    response = real.get("/api/probe/session/write-then-fail")
    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert _committed_rows(engine) == 0


def test_a_slow_statement_stops_at_the_timeout_and_logs_no_bound_value(
    real: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.ERROR, logger="tadrij.errors")
    started = time.monotonic()
    response = real.get("/api/probe/session/slow", params={"email": EMAIL})
    assert 4.5 <= time.monotonic() - started < 6.5  # the 5 s statement timeout
    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"
    assert "sqlstate=57014" in caplog.text  # query_canceled: the record was written
    assert EMAIL not in caplog.text


def test_a_database_error_echoing_a_value_logs_no_bound_value(
    real: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.ERROR, logger="tadrij.errors")
    response = real.get("/api/probe/session/bad-cast", params={"email": EMAIL})
    assert response.status_code == 500
    assert EMAIL not in response.text
    assert "sqlstate=22P02" in caplog.text  # invalid_text_representation
    assert EMAIL not in caplog.text
