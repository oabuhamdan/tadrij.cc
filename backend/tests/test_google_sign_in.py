"""Google sign-in through the HTTP API with a faked provider (ADR 0016, feature
`google-sign-in`): the token exchange and the key fetch are replaced, so no network is used and
the real ID token checks (signature, issuer, audience, nonce, expiry) run on signed tokens."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient
from joserfc import jwt
from joserfc.jwk import RSAKey
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import google
from app.auth.models import Account, AccountIdentity, AccountSession
from app.core import clock
from tests.account_email_support import PASSWORD, Browser
from tests.conftest import FROZEN_NOW, AppFactory, client_for, make_settings

pytestmark = pytest.mark.usefixtures("fresh_buckets")

START = "/api/auth/google/start"
CALLBACK = "/api/auth/google/callback"
FAILED = "/sign-in?error=google"
KEYS = {"google_client_id": "client-id.apps.example", "google_client_secret": "client-secret"}
KEY = RSAKey.generate_key(2048, parameters={"kid": "test-key"})


class FakeProvider:
    """Stands in for Google: signs ID tokens with `KEY` and serves its public key."""

    def __init__(self) -> None:
        self.claims: dict[str, Any] = {}
        self.refuse_code = False

    def id_token(self) -> str:
        return jwt.encode({"alg": "RS256", "kid": "test-key"}, self.claims, KEY)


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeProvider]:
    """Replace the OAuth client and the key fetch inside `app.auth.google`."""
    fake = FakeProvider()

    class FakeClient:
        def __init__(self, **_: Any) -> None:
            pass

        def __enter__(self) -> "FakeClient":
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def fetch_token(self, url: str, **_: Any) -> dict[str, str]:
            if fake.refuse_code:
                raise ValueError("invalid_grant")
            return {"id_token": fake.id_token()}

    class FakeKeys:
        def raise_for_status(self) -> "FakeKeys":
            return self

        def json(self) -> dict[str, Any]:
            return {"keys": [KEY.as_dict(private=False)]}

    monkeypatch.setattr(google, "OAuth2Client", FakeClient)
    monkeypatch.setattr(httpx, "get", lambda *_, **__: FakeKeys())
    yield fake


@pytest.fixture
def on(app_factory: AppFactory) -> Browser:
    """A browser of an app with Google configured."""
    return Browser(app_factory, **KEYS)


def _claims(nonce: str, /, **overrides: Any) -> dict[str, Any]:
    now = int(datetime.fromisoformat(FROZEN_NOW).timestamp())
    values: dict[str, Any] = {
        "iss": "https://accounts.google.com",
        "aud": KEYS["google_client_id"],
        "sub": "google-subject-1",
        "email": "sara@gmail.example",
        "email_verified": True,
        "name": "  Sara Haddad  ",
        "nonce": nonce,
        "iat": now,
        "exp": now + 3600,
    }
    values.update(overrides)
    return values


def _start(client: TestClient, next_path: str | None = None) -> dict[str, str]:
    """Begin the flow; the `state` and `nonce` Google would receive."""
    params = {"next": next_path} if next_path else {}
    response = client.get(START, params=params, follow_redirects=False)
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    return {key: values[0] for key, values in query.items()}


def _finish(
    browser: Browser,
    provider: FakeProvider,
    claims: dict[str, Any] | None = None,
    next_path: str | None = None,
    state: str | None = None,
    **overrides: Any,
) -> Any:
    """A whole login: start, then the callback Google would redirect to."""
    sent = _start(browser.client, next_path)
    provider.claims = claims if claims is not None else _claims(sent["nonce"], **overrides)
    return browser.client.get(
        CALLBACK,
        params={"code": "the-code", "state": state or sent["state"]},
        follow_redirects=False,
    )


def test_it_is_off_without_keys_and_both_routes_answer_404(
    browser: Browser, provider: FakeProvider
) -> None:
    assert browser.client.get(START, follow_redirects=False).status_code == 404
    assert browser.client.get(CALLBACK, follow_redirects=False).status_code == 404
    assert browser.client.get("/api/site").json()["google_sign_in"] is False


def test_site_tells_the_frontend_when_it_is_on(on: Browser) -> None:
    assert on.client.get("/api/site").json()["google_sign_in"] is True


def test_only_one_key_refuses_to_start() -> None:
    with pytest.raises(ValidationError):
        make_settings(google_client_id="only-an-id")
    with pytest.raises(ValidationError):
        make_settings(google_client_secret="only-a-secret")


def test_start_redirects_to_google_with_a_signed_http_only_state_cookie(on: Browser) -> None:
    response = on.client.get(START, follow_redirects=False)
    parts = urlsplit(response.headers["location"])
    query = parse_qs(parts.query)
    assert (parts.scheme, parts.netloc, parts.path) == (
        "https",
        "accounts.google.com",
        "/o/oauth2/v2/auth",
    )
    assert query["client_id"] == [KEYS["google_client_id"]]
    assert query["redirect_uri"] == ["http://localhost:5273/api/auth/google/callback"]
    assert query["response_type"] == ["code"] and query["scope"] == ["openid email profile"]
    assert query["state"][0] != query["nonce"][0]
    cookie = response.headers["set-cookie"].lower()
    assert "tadrij_google_state=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
    assert "max-age=600" in cookie


def test_a_new_google_person_gets_a_verified_account_and_a_session(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    response = _finish(on, provider)
    assert (response.status_code, response.headers["location"]) == (302, "/onboarding")
    assert "tadrij_session=" in response.headers["set-cookie"]
    viewer = on.viewer()
    assert viewer is not None
    assert (viewer["display_name"], viewer["email_verified"]) == ("Sara Haddad", True)
    account = db_session.scalars(select(Account).where(Account.email == "sara@gmail.example")).one()
    assert account.email_verified_at is not None
    assert account.password_hash.startswith("$argon2id$")
    identity = db_session.scalars(select(AccountIdentity)).one()
    assert (identity.provider, identity.subject, identity.account_id) == (
        "google",
        "google-subject-1",
        account.id,
    )


def test_a_google_only_account_has_no_password_to_type(on: Browser, provider: FakeProvider) -> None:
    _finish(on, provider)
    credentials = {"email": "sara@gmail.example", "password": PASSWORD}
    assert on.client.post("/api/auth/sign-in", json=credentials).status_code == 401


def test_the_next_path_is_kept_when_safe_and_dropped_when_not(
    on: Browser, provider: FakeProvider
) -> None:
    assert _finish(on, provider, next_path="/courses?x=1").headers["location"] == "/courses?x=1"
    for unsafe in ("//evil.example", "https://evil.example/", "/\\evil", "/sign-in"):
        assert _finish(on.fresh(), provider, next_path=unsafe).headers["location"] == "/dashboard"


def test_the_name_is_cut_to_eighty_characters(on: Browser, provider: FakeProvider) -> None:
    _finish(on, provider, name="س" * 200)
    viewer = on.viewer()
    assert viewer is not None and len(viewer["display_name"]) == 80


def test_a_returning_google_person_signs_in_to_the_same_account(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    _finish(on, provider)
    second = on.fresh()
    response = _finish(second, provider)
    assert response.headers["location"] == "/dashboard"
    assert db_session.scalar(select(func.count()).select_from(AccountIdentity)) == 1


def test_an_existing_verified_account_is_linked_and_keeps_its_password(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    on.sign_up("sara@gmail.example")
    on.client.post("/api/auth/verify-email", json={"token": on.token_in_last_mail()})
    other = on.fresh()
    response = _finish(other, provider)
    assert response.headers["location"] == "/dashboard"
    assert db_session.scalar(select(func.count()).select_from(AccountIdentity)) == 1
    credentials = {"email": "sara@gmail.example", "password": PASSWORD}
    assert on.another().post("/api/auth/sign-in", json=credentials).status_code == 200


def test_an_existing_unverified_account_loses_its_password_and_sessions(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    squatter = on.another()
    on.sign_up("sara@gmail.example", client=squatter)  # someone pre-registered Sara's address
    other = on.fresh()
    response = _finish(other, provider)
    assert response.headers["location"] == "/dashboard"
    assert on.viewer(squatter) is None
    credentials = {"email": "sara@gmail.example", "password": PASSWORD}
    assert on.another().post("/api/auth/sign-in", json=credentials).status_code == 401
    account = db_session.scalars(select(Account).where(Account.email == "sara@gmail.example")).one()
    assert account.email_verified_at is not None
    sessions = db_session.scalar(
        select(func.count())
        .select_from(AccountSession)
        .where(AccountSession.account_id == account.id)
    )
    assert sessions == 1  # only the Google sign-in's own


def _assert_refused(response: Any, db_session: Session) -> None:
    assert (response.status_code, response.headers["location"]) == (302, FAILED)
    assert "tadrij_session=" not in response.headers["set-cookie"]
    assert "token" not in response.headers["location"]
    assert db_session.scalar(select(func.count()).select_from(AccountIdentity)) == 0


def test_google_saying_the_email_is_not_verified_is_refused(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    _assert_refused(_finish(on, provider, email_verified=False), db_session)


@pytest.mark.parametrize(
    "overrides",
    [
        {"nonce": "another-nonce"},
        {"aud": "someone-elses-client"},
        {"iss": "https://evil.example"},
        {"exp": int(datetime.fromisoformat(FROZEN_NOW).timestamp()) - 3600},
    ],
    ids=["nonce", "audience", "issuer", "expired"],
)
def test_an_id_token_failing_a_check_is_refused(
    on: Browser, provider: FakeProvider, db_session: Session, overrides: dict[str, Any]
) -> None:
    _assert_refused(_finish(on, provider, **overrides), db_session)


def test_an_id_token_signed_by_another_key_is_refused(
    on: Browser, provider: FakeProvider, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    forged = RSAKey.generate_key(2048, parameters={"kid": "test-key"})
    monkeypatch.setattr(
        provider,
        "id_token",
        lambda: jwt.encode({"alg": "RS256", "kid": "test-key"}, provider.claims, forged),
    )
    _assert_refused(_finish(on, provider), db_session)


def test_a_wrong_state_a_missing_cookie_and_a_refused_code_are_refused(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    _assert_refused(_finish(on, provider, state="forged-state"), db_session)
    no_cookie = on.another().get(
        CALLBACK, params={"code": "c", "state": "s"}, follow_redirects=False
    )
    _assert_refused(no_cookie, db_session)
    provider.refuse_code = True
    _assert_refused(_finish(on, provider), db_session)


def test_an_expired_state_cookie_is_refused(
    on: Browser, provider: FakeProvider, db_session: Session
) -> None:
    sent = _start(on.client)
    provider.claims = _claims(sent["nonce"])
    clock.configure(
        make_settings(app_now=datetime.fromisoformat(FROZEN_NOW) + timedelta(minutes=11), **KEYS)
    )
    try:
        response = on.client.get(
            CALLBACK, params={"code": "c", "state": sent["state"]}, follow_redirects=False
        )
    finally:
        clock.configure(make_settings())
    _assert_refused(response, db_session)


def test_the_callback_with_no_parameters_fails_generically(on: Browser) -> None:
    response = client_for(on.app).get(CALLBACK, follow_redirects=False)
    assert (response.status_code, response.headers["location"]) == (302, FAILED)
