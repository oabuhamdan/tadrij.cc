"""CSRF: signed double submit on every state-changing request."""

import pytest
from fastapi.testclient import TestClient

from app.core.settings import get_settings
from tests.conftest import TEST_ORIGIN, AppFactory, client_for, with_csrf
from tests.probes import probe_router

STATE_CHANGING = ["POST", "PUT", "PATCH", "DELETE"]
ALLOWED_ORIGIN = "http://127.0.0.1:5301"  # make_settings' CORS_ORIGINS


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return client_for(app_factory(extra_routers=[probe_router]))


def _set_cookie_header(probe: TestClient) -> str:
    response = probe.get("/api/csrf")
    assert response.status_code == 200
    return response.headers["set-cookie"]


def test_the_token_endpoint_sets_a_readable_lax_cookie(probe: TestClient) -> None:
    response = probe.get("/api/csrf")
    token = response.json()["token"]
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"tadrij_csrf={token};")
    assert "Path=/" in cookie
    assert "SameSite=lax" in cookie
    assert "Secure" in cookie
    assert "HttpOnly" not in cookie
    assert "expires" not in cookie.lower()
    assert "max-age" not in cookie.lower()


def test_the_cookie_is_not_secure_in_development(app_factory: AppFactory) -> None:
    development = client_for(app_factory(app_env="development"))
    assert "Secure" not in _set_cookie_header(development)


def test_a_valid_token_is_kept_and_a_garbled_one_replaced(probe: TestClient) -> None:
    first = probe.get("/api/csrf").json()["token"]
    assert probe.get("/api/csrf").json()["token"] == first
    probe.cookies.clear()
    probe.cookies.set("tadrij_csrf", "x" * 500)
    assert probe.get("/api/csrf").json()["token"] != first


@pytest.mark.parametrize("method", STATE_CHANGING)
def test_a_matching_signed_token_passes(probe: TestClient, method: str) -> None:
    response = with_csrf(probe).request(method, "/api/probe/write")
    assert response.status_code == 200
    assert response.json() == {"written": "yes"}


@pytest.mark.parametrize("method", STATE_CHANGING)
def test_no_header_is_refused(probe: TestClient, method: str) -> None:
    probe.get("/api/csrf")
    response = probe.request(method, "/api/probe/write")
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"
    assert response.json()["fields"] == {}


@pytest.mark.parametrize("method", STATE_CHANGING)
def test_a_header_that_differs_from_the_cookie_is_refused(
    probe: TestClient, app_factory: AppFactory, method: str
) -> None:
    other = client_for(app_factory()).get("/api/csrf").json()["token"]  # signed, not ours
    probe.get("/api/csrf")
    response = probe.request(method, "/api/probe/write", headers={"X-CSRF-Token": other})
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


@pytest.mark.parametrize("method", STATE_CHANGING)
def test_a_badly_signed_token_is_refused_even_when_cookie_and_header_match(
    probe: TestClient, method: str
) -> None:
    forged = "nonce-chosen-by-the-attacker." + "0" * 64
    probe.cookies.set("tadrij_csrf", forged)
    response = probe.request(method, "/api/probe/write", headers={"X-CSRF-Token": forged})
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


def test_a_token_signed_with_another_secret_is_refused(app_factory: AppFactory) -> None:
    other_app = app_factory(secret_key="another-secret-key-that-is-long-enough-987654")
    foreign = client_for(other_app).get("/api/csrf").json()["token"]
    probe = client_for(app_factory(extra_routers=[probe_router]))
    probe.cookies.set("tadrij_csrf", foreign)
    response = probe.post("/api/probe/write", headers={"X-CSRF-Token": foreign})
    assert response.status_code == 403


@pytest.mark.parametrize("method", STATE_CHANGING)
def test_an_origin_outside_the_configured_ones_is_refused(probe: TestClient, method: str) -> None:
    response = with_csrf(probe).request(
        method, "/api/probe/write", headers={"Origin": "https://evil.example"}
    )
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


@pytest.mark.parametrize("origin", [ALLOWED_ORIGIN, TEST_ORIGIN])
def test_a_configured_or_own_origin_passes(probe: TestClient, origin: str) -> None:
    response = with_csrf(probe).post("/api/probe/write", headers={"Origin": origin})
    assert response.status_code == 200


@pytest.mark.parametrize("method", ["GET", "HEAD", "OPTIONS"])
def test_safe_methods_are_never_checked(probe: TestClient, method: str) -> None:
    response = probe.request(method, "/api/health", headers={"Origin": "https://evil.example"})
    assert response.status_code != 403


def test_a_non_ascii_token_is_refused_not_an_error(probe: TestClient) -> None:
    token = ("nonce." + "\u00e9" * 32).encode("latin-1")  # the test client re-encodes as UTF-8
    response = probe.post(
        "/api/probe/write", headers={b"X-CSRF-Token": token, b"Cookie": b"tadrij_csrf=" + token}
    )
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


def _with_session(probe: TestClient, session_cookie: str | None) -> TestClient:
    """`probe` holding `session_cookie` as its session, then a CSRF token fetched for it."""
    probe.cookies.clear()
    if session_cookie:
        probe.cookies.set("tadrij_session", session_cookie)
    return with_csrf(probe)


def test_a_token_is_bound_to_the_session_it_was_issued_for(probe: TestClient) -> None:
    """SEC-02: a token of one session is refused on another, and a signed-out one once signed in."""
    signed_out_token = _with_session(probe, None).headers["X-CSRF-Token"]
    first = _with_session(probe, "session-a-token").headers["X-CSRF-Token"]
    assert probe.post("/api/probe/write").status_code == 200

    probe.cookies.set("tadrij_session", "session-b-token")
    refused = probe.post("/api/probe/write", headers={"X-CSRF-Token": first})
    assert (refused.status_code, refused.json()["code"]) == (403, "csrf_failed")

    probe.cookies.clear()
    probe.cookies.set("tadrij_session", "session-b-token")
    probe.cookies.set("tadrij_csrf", signed_out_token)
    refused = probe.post("/api/probe/write", headers={"X-CSRF-Token": signed_out_token})
    assert (refused.status_code, refused.json()["code"]) == (403, "csrf_failed")

    fresh = probe.get("/api/csrf").json()["token"]  # the token endpoint replaces a foreign token
    assert fresh not in (first, signed_out_token)
    assert probe.post("/api/probe/write", headers={"X-CSRF-Token": fresh}).status_code == 200


def test_signing_in_and_out_issue_a_token_for_the_new_state(app_factory: AppFactory) -> None:
    """SEC-02: the sign-in and sign-out responses carry the new `tadrij_csrf` cookie."""
    browser = with_csrf(client_for(app_factory()))
    before = browser.cookies.get("tadrij_csrf")
    body = {"email": "nour@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    signed_in = browser.cookies.get("tadrij_csrf")
    assert signed_in != before
    assert browser.get("/api/csrf").json()["token"] == signed_in
    assert browser.post("/api/auth/sign-out").status_code == 204
    assert browser.cookies.get("tadrij_csrf") not in (before, signed_in)


@pytest.mark.parametrize("path", ["/api/ai/paths", "/api/mcp"])
def test_a_model_route_skips_csrf_without_a_session_cookie_only(
    app_factory: AppFactory, path: str
) -> None:
    """Model routes (ADR 0017) have no browser to forge; a session cookie brings CSRF back."""
    bare = client_for(app_factory())
    assert bare.post(path, json={}).status_code != 403
    browser = client_for(app_factory())
    browser.cookies.set("tadrij_session", "any-session-value")
    response = browser.post(path, json={})
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


@pytest.mark.parametrize("method", ["PATCH", "PUT", "DELETE"])
def test_a_model_route_skips_csrf_for_every_write_method_without_a_session_cookie(
    app_factory: AppFactory, method: str
) -> None:
    """The exemption is by the `/api/ai/` prefix (ADR 0018), so it covers the edit and delete
    routes too; a session cookie brings CSRF back."""
    path = "/api/ai/paths/some-path"
    bare = client_for(app_factory())
    assert bare.request(method, path).status_code != 403
    browser = client_for(app_factory())
    browser.cookies.set("tadrij_session", "any-session-value")
    response = browser.request(method, path)
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")
