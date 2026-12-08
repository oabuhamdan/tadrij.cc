"""AI path creation switch (spec feature 1 `ai-setting`): admin API, default off, log, guards."""

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""

    def clear() -> None:
        with engine.begin() as connection:
            connection.execute(delete(RateLimitCounter))

    clear()
    yield None
    clear()


def _sign_in(app_factory: AppFactory, email: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    return _sign_in(app_factory, "muna@tadrij.example")


def test_it_is_off_by_default_with_the_addresses(admin: TestClient) -> None:
    response = admin.get(SETTING)
    assert response.status_code == 200
    body = response.json()
    assert (body["enabled"], body["updated_by"]) == (False, None)
    assert "scope" not in body
    base = get_settings().public_base_url.rstrip("/")
    assert body["mcp_url"] == f"{base}/api/mcp"
    assert body["api_url"] == f"{base}/api/ai"


def test_turning_it_on_stamps_the_admin_and_a_get_agrees(
    admin: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        response = admin.put(SETTING, json={"enabled": True})
        again = admin.put(SETTING, json={"enabled": True})
    assert response.status_code == again.status_code == 200
    body = response.json()
    assert (body["enabled"], body["updated_by"]) == (True, "منى العمري")
    assert admin.get(SETTING).json() == body == again.json()
    lines = [r.getMessage() for r in caplog.records if "ai_paths_changed" in r.getMessage()]
    assert len(lines) == 1
    assert lines[0].startswith("admin.ai_paths_changed enabled=true actor=")
    assert "@" not in lines[0]


def test_turning_it_off_again_is_logged(
    admin: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    admin.put(SETTING, json={"enabled": True})
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        assert admin.put(SETTING, json={"enabled": False}).json()["enabled"] is False
    assert any("ai_paths_changed enabled=false" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize(
    "body", [{}, {"enabled": "maybe"}, {"enabled": None}, {"enabled": True, "x": 1}]
)
def test_a_bad_body_is_422(admin: TestClient, body: dict[str, Any]) -> None:
    response = admin.put(SETTING, json=body)
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_the_database_allows_only_the_single_row(db_session: Session) -> None:
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.execute(
            text("INSERT INTO ai_path_setting (id, enabled, updated_at) VALUES (2, true, now())")
        )


def test_routes_refuse_visitors_other_roles_and_a_missing_csrf_token(
    app_factory: AppFactory,
) -> None:
    calls: list[tuple[str, dict[str, Any] | None]] = [
        ("GET", None),
        ("PUT", {"enabled": True}),
    ]
    visitor = with_csrf(client_for(app_factory()))
    for method, body in calls:
        assert visitor.request(method, SETTING, json=body).status_code == 401
    for email in ("nour@tadrij.example", "layla@tadrij.example"):
        person = _sign_in(app_factory, email)
        for method, body in calls:
            assert person.request(method, SETTING, json=body).status_code == 403
    admin = _sign_in(app_factory, "muna@tadrij.example")
    admin.headers.pop("X-CSRF-Token")
    response = admin.put(SETTING, json={"enabled": True})
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_the_write_is_rate_limited(admin: TestClient) -> None:
    codes = [admin.put(SETTING, json={"enabled": bool(i % 2)}).status_code for i in range(60)]
    assert 429 in codes
