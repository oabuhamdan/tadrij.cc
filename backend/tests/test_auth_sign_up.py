"""POST /api/auth/sign-up and the session cookie behind GET /api/viewer (spec feature 1 `sign-up`).

Rate-limit counters commit on their own connection, so the fixture below deletes the
`sign-up` bucket before and after each test (prior art `tests/test_rate_limit.py`).
"""

import hashlib
import json
from collections.abc import Iterator
from datetime import timedelta
from http.cookies import SimpleCookie
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account, AccountSession
from app.core import clock
from app.core.models import RateLimitCounter
from tests.conftest import AppFactory, client_for, make_settings, with_csrf

SIGN_UP = "/api/auth/sign-up"
COOKIE = "tadrij_session"
PASSWORD = "correct horse battery"
THIRTY_DAYS = 30 * 24 * 60 * 60


def _delete_sign_up_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket == "sign-up"))


@pytest.fixture(autouse=True)
def fresh_sign_up_bucket(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-up attempts counted in the frozen minute."""
    _delete_sign_up_buckets(engine)
    yield
    _delete_sign_up_buckets(engine)


@pytest.fixture
def visitor(app_factory: AppFactory) -> TestClient:
    """A browser holding a CSRF token and no session."""
    return with_csrf(client_for(app_factory()))


# The seeded demo accounts (feature 3 `roles`) are in every test database; leave them out.
NOT_DEMO = Account.email.not_like("%@tadrij.example")


def _form(**overrides: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "display_name": "Nour Suleiman",
        "email": "nour@mail.com",
        "password": PASSWORD,
    }
    values.update(overrides)
    return values


def _email_of_length(length: int) -> str:
    domain = "@" + "d" * (length - 64 - 5) + ".org"
    return "a" * 64 + domain


def _set_cookie(response: Any) -> SimpleCookie:
    cookie: SimpleCookie = SimpleCookie()
    for header in response.headers.get_list("set-cookie"):
        cookie.load(header)
    return cookie


def test_sign_up_creates_an_account_and_signs_the_browser_in(visitor: TestClient) -> None:
    response = visitor.post(SIGN_UP, json=_form())
    assert response.status_code == 201
    assert response.json() == {
        "viewer": {
            "display_name": "Nour Suleiman",
            "panels": ["student"],
            "email_verified": False,
        }
    }
    assert visitor.get("/api/viewer").json() == response.json()


def test_the_session_cookie_is_httponly_lax_secure_for_thirty_days(visitor: TestClient) -> None:
    response = visitor.post(SIGN_UP, json=_form())
    morsel = _set_cookie(response)[COOKIE]
    assert morsel["httponly"] is True
    assert morsel["samesite"] == "lax"
    assert morsel["path"] == "/"
    assert morsel["max-age"] == str(THIRTY_DAYS)
    assert morsel["secure"] is True


def test_the_session_cookie_is_not_secure_in_development(app_factory: AppFactory) -> None:
    client = with_csrf(client_for(app_factory(app_env="development")))
    response = client.post(SIGN_UP, json=_form())
    assert _set_cookie(response)[COOKIE]["secure"] == ""


@pytest.mark.parametrize("path", [SIGN_UP, "/api/csrf"])
def test_a_response_setting_a_cookie_is_never_cached(visitor: TestClient, path: str) -> None:
    response = visitor.post(path, json=_form()) if path == SIGN_UP else visitor.get(path)
    assert "set-cookie" in response.headers
    assert response.headers["cache-control"] == "no-store"


def test_the_response_carries_only_the_viewer(visitor: TestClient) -> None:
    body = visitor.post(SIGN_UP, json=_form()).json()
    assert set(body) == {"viewer"}
    assert set(body["viewer"]) == {"display_name", "panels", "email_verified"}
    schemas = visitor.get("/openapi.json").json()
    created = schemas["paths"][SIGN_UP]["post"]["responses"]["201"]
    assert created["content"]["application/json"]["schema"]["$ref"].endswith("/ViewerOut")


@pytest.mark.parametrize(
    "overrides",
    [
        {"display_name": "N"},
        {"display_name": "ن" * 80},
        {"email": _email_of_length(254)},
        {"password": "p" * 8},
        {"password": "p" * 128},
    ],
)
def test_values_at_their_limits_are_accepted(
    visitor: TestClient, overrides: dict[str, str]
) -> None:
    assert visitor.post(SIGN_UP, json=_form(**overrides)).status_code == 201


@pytest.mark.parametrize(
    ("overrides", "field", "reason"),
    [
        ({"display_name": "n" * 81}, "display_name", "too_long"),
        ({"display_name": "    "}, "display_name", "too_short"),
        ({"display_name": "Nour\x07"}, "display_name", "invalid"),
        ({"display_name": "\u200b"}, "display_name", "too_short"),
        ({"display_name": "\u200b\u200d\u2060\u00a0"}, "display_name", "too_short"),
        ({"email": _email_of_length(255)}, "email", "too_long"),
        ({"email": "nour.mail.com"}, "email", "invalid_format"),
        ({"email": "nour@@mail.com"}, "email", "invalid_format"),
        ({"email": "nour@mail"}, "email", "invalid_format"),
        ({"email": "no ur@mail.com"}, "email", "invalid_format"),
        ({"email": "a" * 65 + "@mail.com"}, "email", "invalid_format"),
        ({"password": "p" * 7}, "password", "too_short"),
        ({"password": "p" * 129}, "password", "too_long"),
        ({"surprise": "x"}, "surprise", "invalid"),
    ],
)
def test_values_outside_their_limits_are_refused_by_field(
    visitor: TestClient, overrides: dict[str, str], field: str, reason: str
) -> None:
    response = visitor.post(SIGN_UP, json=_form(**overrides))
    assert response.status_code == 422
    assert response.json() == {
        "code": "validation_error",
        "message": "Some fields are invalid.",
        "fields": {field: reason},
    }


def test_missing_fields_are_named(visitor: TestClient) -> None:
    response = visitor.post(SIGN_UP, json={})
    assert response.status_code == 422
    assert response.json()["fields"] == {
        "display_name": "missing",
        "email": "missing",
        "password": "missing",
    }


def test_the_name_and_email_are_trimmed_and_the_email_lower_cased(
    visitor: TestClient, db_session: Session
) -> None:
    form = _form(display_name="  Nour  ", email="  Nour@Mail.COM ", password=" spaced pass ")
    assert visitor.post(SIGN_UP, json=form).json()["viewer"]["display_name"] == "Nour"
    account = db_session.scalars(select(Account).where(NOT_DEMO)).one()
    assert (account.display_name, account.email) == ("Nour", "nour@mail.com")


@pytest.mark.parametrize(
    ("typed", "stored"),
    [
        ("\u03a3\u03a3@m.co", "\u03c3\u03c3@m.co"),
        ("rene\u0301@mail.com", "ren\u00e9@mail.com"),
        ("STRASSE@m.co", "strasse@m.co"),
        ("\u13a0@m.co", "\uab70@m.co"),
    ],
)
def test_the_email_is_stored_case_folded_and_composed(
    visitor: TestClient, db_session: Session, typed: str, stored: str
) -> None:
    assert visitor.post(SIGN_UP, json=_form(email=typed)).status_code == 201
    assert db_session.scalars(select(Account.email).where(NOT_DEMO)).one() == stored


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("\u03a3\u03a3@m.co", "\u03c3\u03c3@m.co"),
        ("ren\u00e9@mail.com", "rene\u0301@mail.com"),
        ("stra\u00dfe@m.co", "STRASSE@m.co"),
    ],
)
def test_one_email_typed_two_ways_is_one_account(
    visitor: TestClient, app_factory: AppFactory, first: str, second: str
) -> None:
    assert visitor.post(SIGN_UP, json=_form(email=first)).status_code == 201
    other = with_csrf(client_for(app_factory()))
    assert other.post(SIGN_UP, json=_form(email=second)).status_code == 409


def test_the_same_email_in_another_case_is_refused(
    visitor: TestClient, app_factory: AppFactory
) -> None:
    visitor.post(SIGN_UP, json=_form())
    other = with_csrf(client_for(app_factory()))
    response = other.post(SIGN_UP, json=_form(email="NOUR@mail.com"))
    assert response.status_code == 409
    assert response.json() == {
        "code": "account_exists",
        "message": "An account with this email already exists.",
        "fields": {},
    }
    assert "set-cookie" not in response.headers


def test_the_password_is_stored_only_as_an_argon2id_hash(
    visitor: TestClient, db_session: Session
) -> None:
    visitor.post(SIGN_UP, json=_form())
    stored = db_session.scalars(select(Account.password_hash).where(NOT_DEMO)).one()
    assert stored.startswith("$argon2id$")
    assert PASSWORD not in stored


def test_the_session_row_stores_the_token_hash_not_the_token(
    visitor: TestClient, db_session: Session
) -> None:
    token = _set_cookie(visitor.post(SIGN_UP, json=_form()))[COOKIE].value
    session = db_session.scalars(select(AccountSession)).one()
    assert session.token_hash != token
    assert session.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert session.expires_at == clock.now() + timedelta(days=30)


def test_signing_up_again_ends_the_session_the_browser_held(
    visitor: TestClient, app_factory: AppFactory
) -> None:
    old_token = _set_cookie(visitor.post(SIGN_UP, json=_form()))[COOKIE].value
    new_token = _set_cookie(visitor.post(SIGN_UP, json=_form(email="layla@mail.com")))[COOKIE].value
    assert new_token != old_token
    replay = client_for(app_factory())
    replay.cookies.set(COOKIE, old_token)
    assert replay.get("/api/viewer").json() == {"viewer": None}


def test_an_expired_session_reads_as_a_visitor(visitor: TestClient, db_session: Session) -> None:
    visitor.post(SIGN_UP, json=_form())
    now = clock.now()
    db_session.execute(
        update(AccountSession).values(created_at=now - timedelta(days=30), expires_at=now)
    )
    assert visitor.get("/api/viewer").json() == {"viewer": None}


@pytest.mark.parametrize("token", ["not url-safe!", "a" * 129, "unknown-but-well-formed-token"])
def test_a_garbled_or_unknown_cookie_reads_as_a_visitor(
    app_factory: AppFactory, token: str
) -> None:
    client = client_for(app_factory())
    client.cookies.set(COOKIE, token)
    response = client.get("/api/viewer")
    assert response.status_code == 200
    assert response.json() == {"viewer": None}


def test_sign_up_without_a_csrf_token_is_refused(app_factory: AppFactory) -> None:
    response = client_for(app_factory()).post(SIGN_UP, json=_form())
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


def test_sign_ups_over_the_limit_from_one_address_are_refused(app_factory: AppFactory) -> None:
    client = with_csrf(client_for(app_factory(auth_attempts_per_minute=2)))
    statuses = [client.post(SIGN_UP, json={}).status_code for _ in range(2)]
    refused = client.post(SIGN_UP, json=_form())
    assert statuses == [422, 422]
    assert refused.status_code == 429
    assert refused.json()["code"] == "rate_limited"
    assert refused.headers["retry-after"] == "60"


def test_logs_name_the_outcome_but_no_personal_data(
    visitor: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    token = _set_cookie(visitor.post(SIGN_UP, json=_form()))[COOKIE].value
    visitor.post(SIGN_UP, json=_form())
    output = capsys.readouterr().out
    messages = [json.loads(line)["msg"] for line in output.splitlines() if line.strip()]
    assert any(msg.startswith("auth.sign_up outcome=created account_id=") for msg in messages)
    assert "auth.sign_up outcome=exists" in messages
    for secret in ("nour@mail.com", "Nour Suleiman", PASSWORD, token):
        assert secret not in output


@pytest.mark.parametrize("key", ["auth_attempts_per_minute", "sign_in_per_email_per_minute"])
@pytest.mark.parametrize("value", [0, 1001])
def test_auth_limits_outside_1_to_1000_are_refused(key: str, value: int) -> None:
    with pytest.raises(ValidationError):
        make_settings(**{key: value})


@pytest.mark.parametrize("value", ["p" * 7, "p" * 129])
def test_a_demo_password_outside_8_to_128_is_refused(value: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(demo_account_password=value)
