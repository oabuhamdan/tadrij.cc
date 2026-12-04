"""POST /api/auth/sign-in and POST /api/auth/sign-out (spec feature 2 `sign-in`).

Rate-limit counters commit on their own connection, so the fixture below deletes the auth
buckets before and after each test (prior art `tests/test_rate_limit.py`).
"""

import hashlib
import json
from collections.abc import Iterator
from datetime import timedelta
from http.cookies import SimpleCookie
from typing import Any

import pytest
from argon2 import PasswordHasher
from fastapi import APIRouter, Depends, Response
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account, AccountSession
from app.core import clock
from app.core.access import public
from app.core.models import RateLimitCounter
from tests.conftest import AppFactory, client_for, with_csrf

SIGN_UP = "/api/auth/sign-up"
SIGN_IN = "/api/auth/sign-in"
SIGN_OUT = "/api/auth/sign-out"
VIEWER = "/api/viewer"
COOKIE = "tadrij_session"
EMAIL = "nour@mail.com"
PASSWORD = "correct horse battery"
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")
INVALID = {
    "code": "invalid_credentials",
    "message": "Email or password is incorrect.",
    "fields": {},
}


def _delete_auth_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
        )


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-up or sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


@pytest.fixture
def browser(app_factory: AppFactory) -> TestClient:
    """A browser holding a CSRF token and no session."""
    return with_csrf(client_for(app_factory()))


@pytest.fixture
def account(app_factory: AppFactory) -> str:
    """An account (Nour, `EMAIL`, `PASSWORD`) made through sign-up in another browser; its
    session cookie value."""
    response = with_csrf(client_for(app_factory())).post(
        SIGN_UP, json={"display_name": "Nour", "email": EMAIL, "password": PASSWORD}
    )
    assert response.status_code == 201
    return _set_cookie(response)[COOKIE].value


def _credentials(**overrides: Any) -> dict[str, Any]:
    values: dict[str, Any] = {"email": EMAIL, "password": PASSWORD}
    values.update(overrides)
    return values


def _set_cookie(response: Any) -> SimpleCookie:
    cookie: SimpleCookie = SimpleCookie()
    for header in response.headers.get_list("set-cookie"):
        cookie.load(header)
    return cookie


def _hash_of(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _reads_as(app_factory: AppFactory, token: str) -> object:
    """The viewer a fresh browser holding only `token` sees."""
    replay = client_for(app_factory())
    replay.cookies.set(COOKIE, token)
    return replay.get(VIEWER).json()["viewer"]


def test_signing_in_returns_the_viewer_and_signs_the_browser_in(
    browser: TestClient, account: str
) -> None:
    response = browser.post(SIGN_IN, json=_credentials())
    assert response.status_code == 200
    assert response.json() == {
        "viewer": {"display_name": "Nour", "panels": ["student"], "email_verified": False}
    }
    assert browser.get(VIEWER).json() == response.json()
    morsel = _set_cookie(response)[COOKIE]
    assert (morsel["httponly"], morsel["samesite"], morsel["path"]) == (True, "lax", "/")


def test_signing_in_replaces_the_session_the_browser_sent(
    app_factory: AppFactory, account: str
) -> None:
    signed_up = client_for(app_factory())
    signed_up.cookies.set(COOKIE, account)
    with_csrf(signed_up)  # the token is bound to the session the browser holds
    new_token = _set_cookie(signed_up.post(SIGN_IN, json=_credentials()))[COOKIE].value
    assert new_token != account
    assert _reads_as(app_factory, account) is None
    assert _reads_as(app_factory, new_token) == {
        "display_name": "Nour",
        "panels": ["student"],
        "email_verified": False,
    }


def test_signing_in_deletes_the_accounts_expired_sessions_only(
    browser: TestClient, account: str, app_factory: AppFactory, db_session: Session
) -> None:
    live = _set_cookie(with_csrf(client_for(app_factory())).post(SIGN_IN, json=_credentials()))
    now = clock.now()
    db_session.execute(
        update(AccountSession)
        .where(AccountSession.token_hash != _hash_of(live[COOKIE].value))
        .values(created_at=now - timedelta(days=30), expires_at=now)
    )
    browser.post(SIGN_IN, json=_credentials())
    remaining = db_session.scalars(select(AccountSession).where(AccountSession.expires_at > now))
    assert len(remaining.all()) == 2
    assert db_session.scalar(select(func.count()).select_from(AccountSession)) == 2


def test_a_wrong_password_and_an_unknown_email_get_the_same_answer(
    browser: TestClient, account: str
) -> None:
    wrong_password = browser.post(SIGN_IN, json=_credentials(password="not the password"))
    unknown_email = browser.post(SIGN_IN, json=_credentials(email="nobody@mail.com"))
    for response in (wrong_password, unknown_email):
        assert response.status_code == 401
        assert response.json() == INVALID
        assert "set-cookie" not in response.headers
    assert wrong_password.content == unknown_email.content


@pytest.mark.parametrize("email", ["  NOUR@Mail.COM ", "Nour@mail.com"])
def test_the_email_matches_however_it_is_capitalised(
    browser: TestClient, account: str, email: str
) -> None:
    assert browser.post(SIGN_IN, json=_credentials(email=email)).status_code == 200


def test_an_email_typed_composed_or_decomposed_is_one_account(
    app_factory: AppFactory, browser: TestClient
) -> None:
    composed, decomposed = "rené@mail.com", "rené@MAIL.com"
    form = {"display_name": "René", "email": composed, "password": PASSWORD}
    assert with_csrf(client_for(app_factory())).post(SIGN_UP, json=form).status_code == 201
    assert browser.post(SIGN_IN, json=_credentials(email=decomposed)).status_code == 200


def test_a_password_is_not_trimmed(browser: TestClient, account: str) -> None:
    response = browser.post(SIGN_IN, json=_credentials(password=f" {PASSWORD} "))
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        ({}, {"email": "missing", "password": "missing"}),
        (_credentials(email="", password=""), {"email": "missing", "password": "missing"}),
        (_credentials(email="   "), {"email": "missing"}),
        (_credentials(password="p" * 129), {"password": "too_long"}),
        (_credentials(email="a" * 250 + "@m.co"), {"email": "too_long"}),
        (_credentials(remember=True), {"remember": "invalid"}),
    ],
)
def test_invalid_bodies_are_refused_by_field(
    browser: TestClient, body: dict[str, Any], fields: dict[str, str]
) -> None:
    response = browser.post(SIGN_IN, json=body)
    assert response.status_code == 422
    assert response.json() == {
        "code": "validation_error",
        "message": "Some fields are invalid.",
        "fields": fields,
    }


def test_a_password_of_128_characters_is_checked(browser: TestClient, account: str) -> None:
    assert browser.post(SIGN_IN, json=_credentials(password="p" * 128)).json() == INVALID


def test_an_outdated_hash_is_replaced_on_success(
    browser: TestClient, account: str, db_session: Session
) -> None:
    weak = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash(PASSWORD)
    db_session.execute(update(Account).where(Account.email == EMAIL).values(password_hash=weak))
    assert browser.post(SIGN_IN, json=_credentials()).status_code == 200
    stored = db_session.scalars(select(Account.password_hash).where(Account.email == EMAIL)).one()
    assert stored != weak
    assert not PasswordHasher().check_needs_rehash(stored)
    assert PasswordHasher().verify(stored, PASSWORD)


def test_signing_out_ends_the_session_and_clears_the_cookie(
    app_factory: AppFactory, account: str
) -> None:
    signed_in = client_for(app_factory())
    signed_in.cookies.set(COOKIE, account)
    with_csrf(signed_in)
    response = signed_in.post(SIGN_OUT)
    assert response.status_code == 204
    assert response.content == b""
    morsel = _set_cookie(response)[COOKIE]
    assert morsel.value == ""
    assert morsel["max-age"] == "0"
    assert (morsel["httponly"], morsel["samesite"], morsel["path"]) == (True, "lax", "/")
    assert morsel["secure"] is True
    assert signed_in.get(VIEWER).json() == {"viewer": None}
    assert _reads_as(app_factory, account) is None


def test_signing_out_while_signed_out_still_answers_204(browser: TestClient) -> None:
    assert browser.post(SIGN_OUT).status_code == 204


@pytest.mark.parametrize("path", [SIGN_IN, SIGN_OUT])
def test_sign_in_and_sign_out_need_a_csrf_token(app_factory: AppFactory, path: str) -> None:
    response = client_for(app_factory()).post(path, json=_credentials())
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


@pytest.mark.parametrize("path", [SIGN_IN, SIGN_OUT])
def test_sign_in_and_sign_out_are_never_cached(
    browser: TestClient, account: str, path: str
) -> None:
    response = browser.post(path, json=_credentials())
    assert "set-cookie" in response.headers
    assert response.headers["cache-control"] == "no-store"


_cached_cookie_router = APIRouter(prefix="/probe", dependencies=[Depends(public)])


@_cached_cookie_router.get("/cached-with-cookie")
def _cached_with_cookie(response: Response) -> dict[str, bool]:
    response.headers["Cache-Control"] = "public, max-age=300"
    response.set_cookie("probe", "1")
    return {"ok": True}


def test_a_route_that_sets_a_cookie_cannot_make_its_response_cacheable(
    app_factory: AppFactory,
) -> None:
    client = client_for(app_factory(extra_routers=[_cached_cookie_router]))
    response = client.get("/api/probe/cached-with-cookie")
    assert "set-cookie" in response.headers
    assert response.headers["cache-control"] == "no-store"


def test_sign_ins_over_the_limit_from_one_address_are_refused(
    app_factory: AppFactory, account: str
) -> None:
    client = with_csrf(client_for(app_factory(auth_attempts_per_minute=2)))
    statuses = [client.post(SIGN_IN, json={}).status_code for _ in range(2)]
    refused = client.post(SIGN_IN, json=_credentials())
    assert statuses == [422, 422]
    assert refused.status_code == 429
    assert refused.json()["code"] == "rate_limited"
    assert refused.headers["retry-after"] == "60"


def test_sign_ins_over_the_limit_for_one_email_are_refused_from_any_address(
    app_factory: AppFactory, account: str
) -> None:
    app = app_factory(sign_in_per_email_per_minute=2)

    def from_address(address: str, **overrides: Any) -> Any:
        client = with_csrf(client_for(app, client=(address, 50000)))
        return client.post(SIGN_IN, json=_credentials(**overrides))

    first = from_address("203.0.113.1", password="wrong password")
    second = from_address("203.0.113.2", email="NOUR@mail.com")
    third = from_address("203.0.113.3")
    other_email = from_address("203.0.113.4", email="layla@mail.com")
    assert (first.status_code, second.status_code) == (401, 200)
    assert third.status_code == 429
    assert third.json()["code"] == "rate_limited"
    assert "set-cookie" not in third.headers
    assert other_email.status_code == 401


def test_logs_name_the_outcome_but_no_personal_data(
    app_factory: AppFactory, account: str, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    app = app_factory(sign_in_per_email_per_minute=2)
    client = with_csrf(client_for(app))
    client.post(SIGN_IN, json=_credentials(password="wrong password"))
    token = _set_cookie(client.post(SIGN_IN, json=_credentials()))[COOKIE].value
    client.post(SIGN_IN, json=_credentials())
    client.post(SIGN_OUT)
    output = capsys.readouterr().out
    messages = [json.loads(line)["msg"] for line in output.splitlines() if line.strip()]
    assert "auth.sign_in outcome=failed" in messages
    assert any(msg.startswith("auth.sign_in outcome=succeeded account_id=") for msg in messages)
    assert "auth.sign_in outcome=throttled" in messages
    assert "auth.sign_out" in messages
    for secret in (EMAIL, PASSWORD, "wrong password", token, account):
        assert secret not in output
