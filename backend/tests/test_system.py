"""GET /api/health and GET /api/time."""

import time

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from tests.conftest import AppFactory, client_for, make_settings


def test_health_is_ok_when_the_database_answers(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    "unreachable",
    [
        "postgresql+psycopg://masar:x@127.0.0.1:1/masar_test_down",  # refused at once
        "postgresql+psycopg://masar:x@10.255.255.1:5432/masar_test_down",  # never answers
    ],
)
def test_health_is_503_within_the_probe_timeout_when_the_database_is_down(
    app_factory: AppFactory, unreachable: str
) -> None:
    client = client_for(app_factory(database_url=unreachable))
    started = time.monotonic()
    response = client.get("/api/health")
    assert time.monotonic() - started < 3
    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"
    assert response.json()["fields"] == {}


def test_time_reports_the_frozen_sample_instant(client: TestClient) -> None:
    response = client.get("/api/time")
    assert response.status_code == 200
    assert response.json() == {
        "now": "2026-10-20T14:00:00Z",
        "timezone": "Asia/Amman",
        "frozen": True,
    }


def test_time_follows_the_real_clock_without_masar_now(app_factory: AppFactory) -> None:
    body = client_for(app_factory(masar_now=None)).get("/api/time").json()
    assert body["frozen"] is False
    assert body["now"].endswith("Z")
    assert body["now"] > "2026-10-20T14:00:00Z"


def test_time_honours_masar_tz(app_factory: AppFactory) -> None:
    body = client_for(app_factory(masar_tz="Europe/Berlin")).get("/api/time").json()
    assert body["timezone"] == "Europe/Berlin"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("masar_tz", "Mars/Olympus"),
        ("masar_now", "next tuesday"),
        ("masar_now", "2026-10-20T17:00"),
    ],
)
def test_an_invalid_clock_setting_refuses_to_start(key: str, value: str) -> None:
    with pytest.raises(ValidationError) as refused:
        make_settings(**{key: value})
    assert key in str(refused.value)
    assert value not in str(refused.value)
