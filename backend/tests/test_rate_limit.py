"""`rate_limit(bucket, per_minute)`: per client, per bucket, per app-clock minute.

The counter commits on its own connection (so failed requests count too); unlike most tests
these rows really commit, and the fixture deletes the probe buckets before and after.
"""

import hashlib
import hmac
from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, insert, select

from app.core.models import RateLimitCounter
from tests.conftest import AppFactory, client_for, make_settings
from tests.probes import RATE_LIMIT_BUCKET, RATE_LIMIT_PER_MINUTE, probe_router

ClientBuilder = Callable[..., TestClient]
LIMIT = RATE_LIMIT_PER_MINUTE
PROBE_BUCKETS = (RATE_LIMIT_BUCKET, "probe-rate-default")


def _delete_probe_rows(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(PROBE_BUCKETS))
        )


@pytest.fixture
def build(app_factory: AppFactory, engine: Engine) -> Iterator[ClientBuilder]:
    """`build(client=(address, port), **settings)`: a probe client on its own app."""
    _delete_probe_rows(engine)
    apps = []

    def make(client: tuple[str, int] = ("203.0.113.7", 50000), **overrides: Any) -> TestClient:
        app = app_factory(extra_routers=[probe_router], **overrides)
        apps.append(app)
        return client_for(app, client=client)

    yield make
    for app in apps:
        app.state.engine.dispose()
        app.state.probe_engine.dispose()
    _delete_probe_rows(engine)


def _hit(client: TestClient, times: int, path: str = "/api/probe/limited") -> list[int]:
    return [client.get(path).status_code for _ in range(times)]


def test_requests_up_to_the_limit_pass_and_the_next_is_refused(build: ClientBuilder) -> None:
    client = build()
    assert _hit(client, LIMIT) == [200] * LIMIT
    refused = client.get("/api/probe/limited")
    assert refused.status_code == 429
    assert refused.json() == {
        "code": "rate_limited",
        "message": "Too many requests. Try again later.",
        "fields": {},
    }
    assert refused.headers["retry-after"] == "60"  # the frozen clock is at hh:mm:00


def test_retry_after_counts_down_to_the_next_minute(build: ClientBuilder) -> None:
    client = build(masar_now="2026-10-20T17:00:45+03:00")
    _hit(client, LIMIT)
    assert client.get("/api/probe/limited").headers["retry-after"] == "15"


def test_another_client_address_has_its_own_count(build: ClientBuilder) -> None:
    first = build(client=("203.0.113.7", 50000))
    _hit(first, LIMIT + 1)
    second = build(client=("198.51.100.4", 50000))
    assert second.get("/api/probe/limited").status_code == 200


def test_another_bucket_has_its_own_count(build: ClientBuilder) -> None:
    client = build()
    _hit(client, LIMIT + 1)
    assert client.get("/api/probe/limited-default").status_code == 200


def test_the_default_limit_comes_from_the_settings(build: ClientBuilder) -> None:
    client = build(rate_limit_writes_per_minute=2)
    assert _hit(client, 3, "/api/probe/limited-default") == [200, 200, 429]


def test_the_next_app_clock_minute_starts_a_new_count(build: ClientBuilder) -> None:
    _hit(build(masar_now="2026-10-20T17:00:59+03:00"), LIMIT + 1)
    later = build(masar_now="2026-10-20T17:01:00+03:00")
    assert later.get("/api/probe/limited").status_code == 200


def test_the_stored_client_key_is_an_hmac_not_the_address(
    build: ClientBuilder, engine: Engine
) -> None:
    _hit(build(client=("203.0.113.7", 50000)), 2)
    with engine.connect() as connection:
        rows = connection.execute(
            select(RateLimitCounter.client_key, RateLimitCounter.hits).where(
                RateLimitCounter.bucket == RATE_LIMIT_BUCKET
            )
        ).all()
    secret = make_settings().secret_key.encode()
    expected = hmac.new(secret, b"203.0.113.7", hashlib.sha256).hexdigest()
    assert [(row.client_key, row.hits) for row in rows] == [(expected, 2)]
    assert "203.0.113" not in rows[0].client_key


def test_forwarded_for_is_ignored_unless_proxy_headers_are_trusted(build: ClientBuilder) -> None:
    client = build()
    _hit(client, LIMIT + 1)
    spoofed = client.get("/api/probe/limited", headers={"X-Forwarded-For": "192.0.2.99"})
    assert spoofed.status_code == 429


def test_with_trusted_proxy_headers_the_last_forwarded_hop_is_the_client(
    build: ClientBuilder,
) -> None:
    client = build(trust_proxy_headers=True)
    via = {"X-Forwarded-For": "192.0.2.1, 192.0.2.50"}
    assert [client.get("/api/probe/limited", headers=via).status_code for _ in range(4)] == [
        200,
        200,
        200,
        429,
    ]
    first_hop_changed = {"X-Forwarded-For": "192.0.2.2, 192.0.2.50"}
    assert client.get("/api/probe/limited", headers=first_hop_changed).status_code == 429
    other_last_hop = {"X-Forwarded-For": "192.0.2.1, 192.0.2.51"}
    assert client.get("/api/probe/limited", headers=other_last_hop).status_code == 200


def test_counters_older_than_a_day_are_cleaned_up(build: ClientBuilder, engine: Engine) -> None:
    stale = datetime.fromisoformat("2026-10-20T17:00:00+03:00")
    with engine.begin() as connection:
        connection.execute(
            insert(RateLimitCounter).values(
                bucket=RATE_LIMIT_BUCKET, client_key="old", window_start=stale, hits=1
            )
        )
    build(masar_now="2026-10-22T17:00:00+03:00").get("/api/probe/limited")
    with engine.connect() as connection:
        keys = connection.scalars(
            select(RateLimitCounter.client_key).where(RateLimitCounter.bucket == RATE_LIMIT_BUCKET)
        ).all()
    assert "old" not in keys
    assert len(keys) == 1
