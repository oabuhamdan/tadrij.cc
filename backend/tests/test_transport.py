"""Security headers, CORS and the request size limit, on every kind of response."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.conftest import AppFactory, client_for, with_csrf
from tests.probes import probe_router

ALLOWED_ORIGIN = "http://127.0.0.1:5301"  # make_settings' CORS_ORIGINS
OTHER_ORIGIN = "https://evil.example"
LIMIT = 2048

BASELINE_HEADERS = {
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "x-frame-options": "DENY",
    "cross-origin-opener-policy": "same-origin",
    "permissions-policy": "camera=(), microphone=(), geolocation=()",
    "cache-control": "no-store",
}


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return with_csrf(client_for(app_factory(extra_routers=[probe_router], max_request_bytes=LIMIT)))


def _assert_baseline(response: Response) -> None:
    for name, value in BASELINE_HEADERS.items():
        assert response.headers.get(name) == value, name
    assert response.headers.get("x-request-id")


def _responses(probe: TestClient) -> Iterator[tuple[int, Response]]:
    yield 200, probe.get("/api/health")
    yield 404, probe.get("/api/nowhere")
    yield 422, probe.post("/api/probe/validate", json={})
    yield 500, probe.get("/api/probe/boom")
    yield 413, probe.post("/api/probe/body-size", content=b"x" * (LIMIT + 1))
    yield 403, probe.post("/api/probe/write", headers={"X-CSRF-Token": "forged"})


def test_every_response_carries_the_security_headers_and_a_request_id(probe: TestClient) -> None:
    for status, response in _responses(probe):
        assert response.status_code == status
        _assert_baseline(response)
        assert "strict-transport-security" not in response.headers


def test_hsts_is_sent_in_production_only(app_factory: AppFactory) -> None:
    production = app_factory(
        app_env="production",
        app_now=None,
        database_url="postgresql+psycopg://tadrij:prod-password@127.0.0.1:1/tadrij_test_x",
        cors_origins="https://tadrij.example",
        contact_email="hello@tadrij.org",
        mail_backend="smtp",
        smtp_host="smtp.tadrij.org",
        mail_from="no-reply@tadrij.org",
        public_base_url="https://tadrij.org",
        demo_invitation_token="",
    )
    response = client_for(production).get("/api/nowhere")
    _assert_baseline(response)
    assert response.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"


def test_a_configured_origin_may_read_responses_with_credentials(probe: TestClient) -> None:
    response = probe.get("/api/health", headers={"Origin": ALLOWED_ORIGIN})
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "Origin" in response.headers["vary"]


def test_a_configured_origin_passes_the_preflight(probe: TestClient) -> None:
    response = probe.options(
        "/api/probe/write",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-csrf-token",
        },
    )
    assert response.status_code == 204
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"
    assert response.headers["access-control-allow-methods"] == "GET, POST, PUT, PATCH, DELETE"
    allowed_headers = response.headers["access-control-allow-headers"]
    assert allowed_headers == "Content-Type, X-CSRF-Token, X-Request-ID"
    _assert_baseline(response)


def test_an_unlisted_origin_gets_no_cors_header(probe: TestClient) -> None:
    simple = probe.get("/api/health", headers={"Origin": OTHER_ORIGIN})
    preflight = probe.options(
        "/api/probe/write",
        headers={"Origin": OTHER_ORIGIN, "Access-Control-Request-Method": "POST"},
    )
    assert simple.status_code == 200
    assert preflight.status_code == 403
    assert preflight.json()["code"] == "forbidden"
    for response in (simple, preflight):
        assert not [name for name in response.headers if name.startswith("access-control-")]


def test_a_body_of_exactly_the_limit_is_accepted(probe: TestClient) -> None:
    response = probe.post("/api/probe/body-size", content=b"x" * LIMIT)
    assert response.status_code == 200
    assert response.json() == {"bytes": LIMIT}


def test_a_declared_length_over_the_limit_is_refused(probe: TestClient) -> None:
    response = probe.post("/api/probe/body-size", content=b"x" * (LIMIT + 1))
    assert response.status_code == 413
    assert response.json() == {
        "code": "payload_too_large",
        "message": "The request is too large.",
        "fields": {},
    }


def test_a_chunked_body_over_the_limit_is_cut_off(probe: TestClient) -> None:
    def chunks() -> Iterator[bytes]:
        yield b"x" * LIMIT
        yield b"x"

    exact = probe.post("/api/probe/body-size", content=iter([b"x" * LIMIT]))
    over = probe.post("/api/probe/body-size", content=chunks())
    assert "content-length" not in over.request.headers
    assert exact.status_code == 200
    assert over.status_code == 413
    assert over.json()["code"] == "payload_too_large"
