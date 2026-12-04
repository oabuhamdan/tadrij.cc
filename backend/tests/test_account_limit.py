"""SEC-05: one default per-account limit for signed-in writes, on every route."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete

from app.auth.account_limit import BUCKET
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from tests.conftest import AppFactory, client_for, with_csrf

LIMIT = 3
WRITE = "/api/live/sessions/nothing-here/registration"  # a signed-in write that answers 404


@pytest.fixture(autouse=True)
def clean_buckets(engine: Engine) -> Iterator[None]:
    """Rate-limit counters commit on their own connection: clear them around each test."""

    def clear() -> None:
        with engine.begin() as connection:
            connection.execute(delete(RateLimitCounter))

    clear()
    yield
    clear()


def _signed_in(app_factory: AppFactory, name: str) -> TestClient:
    browser = with_csrf(client_for(app_factory(rate_limit_account_writes_per_minute=LIMIT)))
    body = {"email": f"{name}@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


def test_the_write_over_the_limit_is_429_and_another_account_is_unaffected(
    app_factory: AppFactory,
) -> None:
    nour, layla = _signed_in(app_factory, "nour"), _signed_in(app_factory, "layla")
    assert [nour.put(WRITE).status_code for _ in range(LIMIT)] == [404] * LIMIT
    refused = nour.put(WRITE)
    assert (refused.status_code, refused.json()["code"]) == (429, "rate_limited")
    assert "retry-after" in refused.headers
    assert layla.put(WRITE).status_code == 404
    assert BUCKET == "account-writes"


def test_reads_are_not_counted(app_factory: AppFactory) -> None:
    nour = _signed_in(app_factory, "nour")
    assert [nour.get("/api/health").status_code for _ in range(LIMIT + 2)] == [200] * (LIMIT + 2)
    assert nour.put(WRITE).status_code == 404
