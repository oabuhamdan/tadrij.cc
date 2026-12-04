"""Email confirmation and password reset through the HTTP API (ADR 0016, features
`email-verification` and `password-reset`)."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import email_tokens
from app.auth.email_tokens import Purpose
from app.auth.models import Account
from app.core import clock
from tests.account_email_support import PASSWORD, Browser, DownMailer
from tests.conftest import FROZEN_NOW, AppFactory, client_for, make_settings

pytestmark = pytest.mark.usefixtures("fresh_buckets")

VERIFY = "/api/auth/verify-email"
RESEND = "/api/auth/resend-verification"
FORGOT = "/api/auth/forgot-password"
RESET = "/api/auth/reset-password"
EMAIL = "nour@mail.com"
NEW_PASSWORD = "a brand new password"
INVALID = {"code": "invalid_token", "message": "This link is invalid or has expired.", "fields": {}}
SECRET = make_settings().secret_key


@pytest.fixture(autouse=True)
def real_clock_after() -> Iterator[None]:
    """Tests that age tokens move the app clock; put it back afterwards."""
    yield None
    clock.configure(make_settings())


def _later(delta: timedelta) -> None:
    """Move the frozen app clock forward by `delta`."""
    start = datetime.fromisoformat(FROZEN_NOW)
    clock.configure(make_settings(app_now=start + delta))


def _account(db_session: Session, email: str = EMAIL) -> Account:
    return db_session.scalars(select(Account).where(Account.email == email)).one()


# ---- email-verification ----


def test_sign_up_mails_a_bilingual_confirmation_link_and_starts_unverified(
    browser: Browser,
) -> None:
    browser.sign_up()
    assert browser.viewer() is not None
    assert browser.viewer()["email_verified"] is False  # type: ignore[index]
    (message,) = browser.mailer.sent
    body = message.get_content()
    assert message["To"] == EMAIL
    assert body.index("مرحبًا") < body.index("Welcome")
    assert "http://localhost:5273/verify-email?token=" in body


def test_sign_up_still_succeeds_when_mail_is_unavailable(app_factory: AppFactory) -> None:
    browser = Browser(app_factory)
    browser.app.state.mailer = DownMailer()
    browser.sign_up()
    assert browser.viewer() is not None


def test_verifying_with_the_mailed_token_confirms_the_email_and_is_idempotent(
    browser: Browser,
) -> None:
    browser.sign_up()
    token = browser.token_in_last_mail()
    visitor = browser.another()  # public: no session needed
    assert visitor.post(VERIFY, json={"token": token}).status_code == 204
    assert visitor.post(VERIFY, json={"token": token}).status_code == 204
    assert browser.viewer()["email_verified"] is True  # type: ignore[index]


@pytest.mark.parametrize("kind", ["garbage", "tampered", "expired", "other_purpose", "empty"])
def test_a_bad_verification_token_is_one_generic_400(browser: Browser, kind: str) -> None:
    browser.sign_up()
    token = browser.token_in_last_mail()
    bad = {
        "garbage": "not-a-token",
        "tampered": token[:-2] + ("AA" if not token.endswith("AA") else "BB"),
        "expired": token,
        "other_purpose": email_tokens.issue(SECRET, Purpose.reset_password, {"a": 1}),
        "empty": "",
    }[kind]
    if kind == "expired":
        _later(timedelta(days=3, seconds=1))
    response = browser.another().post(VERIFY, json={"token": bad})
    assert (response.status_code, response.json()) == (400, INVALID)
    assert browser.viewer()["email_verified"] is False  # type: ignore[index]


def test_verify_email_needs_csrf_and_is_rate_limited(browser: Browser) -> None:
    assert client_for(browser.app).post(VERIFY, json={"token": "x"}).status_code == 403
    codes = [browser.client.post(VERIFY, json={"token": "x"}).status_code for _ in range(11)]
    assert codes[:10] == [400] * 10
    assert codes[10] == 429


def test_resend_needs_a_session(browser: Browser) -> None:
    assert browser.client.post(RESEND).status_code == 401


def test_resend_mails_a_new_link_once_a_minute(browser: Browser) -> None:
    browser.sign_up()
    assert browser.client.post(RESEND).status_code == 204
    assert len(browser.mailer.sent) == 2
    again = browser.client.post(RESEND)
    assert again.status_code == 429
    assert len(browser.mailer.sent) == 2


def test_resend_does_nothing_for_a_verified_account(browser: Browser) -> None:
    browser.sign_up()
    browser.client.post(VERIFY, json={"token": browser.token_in_last_mail()})
    assert browser.client.post(RESEND).status_code == 204
    assert len(browser.mailer.sent) == 1


def test_resend_answers_503_when_mail_is_unavailable(app_factory: AppFactory) -> None:
    browser = Browser(app_factory)
    browser.sign_up()
    browser.app.state.mailer = DownMailer()
    response = browser.client.post(RESEND)
    assert response.status_code == 503
    assert response.json()["code"] == "mail_unavailable"


def test_existing_accounts_are_grandfathered_as_verified(browser: Browser) -> None:
    signed_in = browser.client.post(
        "/api/auth/sign-in",
        json={"email": "nour@tadrij.example", "password": "tadrij-demo-password"},
    )
    assert signed_in.json()["viewer"]["email_verified"] is True


# ---- password-reset ----


def test_forgot_password_answers_the_same_for_known_and_unknown_addresses(
    browser: Browser,
) -> None:
    browser.sign_up()
    known = browser.another().post(FORGOT, json={"email": EMAIL})
    unknown = browser.another().post(FORGOT, json={"email": "nobody@mail.com"})
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())
    assert known.status_code == 202
    assert [m["To"] for m in browser.mailer.sent] == [EMAIL, EMAIL]  # sign-up + reset


def test_forgot_password_mails_a_bilingual_link_that_works_once(
    browser: Browser, db_session: Session
) -> None:
    browser.sign_up()
    browser.client.post(FORGOT, json={"email": EMAIL})
    body = browser.mailer.sent[-1].get_content()
    assert body.index("طلبتَ") < body.index("You asked")
    assert "http://localhost:5273/reset-password?token=" in body
    token = browser.token_in_last_mail()
    done = browser.client.post(RESET, json={"token": token, "password": NEW_PASSWORD})
    assert done.status_code == 204
    replay = browser.client.post(RESET, json={"token": token, "password": "yet another one"})
    assert (replay.status_code, replay.json()) == (400, INVALID)
    assert _account(db_session).email_verified_at is not None


def test_reset_sets_the_password_ends_every_session_and_does_not_sign_in(
    browser: Browser,
) -> None:
    other = browser.another()
    browser.sign_up(client=other)
    assert browser.viewer(other) is not None
    browser.client.post(FORGOT, json={"email": EMAIL})
    token = browser.token_in_last_mail()
    assert (
        browser.client.post(RESET, json={"token": token, "password": NEW_PASSWORD}).status_code
        == 204
    )
    assert browser.viewer(other) is None
    assert browser.viewer() is None
    credentials = {"email": EMAIL, "password": PASSWORD}
    assert browser.client.post("/api/auth/sign-in", json=credentials).status_code == 401
    credentials["password"] = NEW_PASSWORD
    assert browser.client.post("/api/auth/sign-in", json=credentials).status_code == 200


@pytest.mark.parametrize("kind", ["garbage", "tampered", "expired", "other_purpose"])
def test_a_bad_reset_token_is_one_generic_400(browser: Browser, kind: str) -> None:
    browser.sign_up()
    browser.client.post(FORGOT, json={"email": EMAIL})
    token = browser.token_in_last_mail()
    bad = {
        "garbage": "x",
        "tampered": token[:-2] + ("AA" if not token.endswith("AA") else "BB"),
        "expired": token,
        "other_purpose": email_tokens.issue(SECRET, Purpose.verify_email, {"a": 1}),
    }[kind]
    if kind == "expired":
        _later(timedelta(hours=1, seconds=1))
    response = browser.client.post(RESET, json={"token": bad, "password": NEW_PASSWORD})
    assert (response.status_code, response.json()) == (400, INVALID)


def test_reset_applies_the_sign_up_password_policy(browser: Browser) -> None:
    browser.sign_up()
    browser.client.post(FORGOT, json={"email": EMAIL})
    token = browser.token_in_last_mail()
    response = browser.client.post(RESET, json={"token": token, "password": "short"})
    assert response.status_code == 422
    assert "password" in response.json()["fields"]
    assert (
        browser.client.post(RESET, json={"token": token, "password": NEW_PASSWORD}).status_code
        == 204
    )


def test_a_token_for_an_unknown_account_is_refused(browser: Browser) -> None:
    token = email_tokens.issue(SECRET, Purpose.reset_password, {"a": 999999999, "h": "x"})
    response = browser.client.post(RESET, json={"token": token, "password": NEW_PASSWORD})
    assert (response.status_code, response.json()) == (400, INVALID)


def test_forgot_password_is_limited_per_email_and_per_address(browser: Browser) -> None:
    codes = [
        browser.client.post(FORGOT, json={"email": "who@mail.com"}).status_code for _ in range(4)
    ]
    assert codes == [202, 202, 202, 429]
    per_address = [
        browser.client.post(FORGOT, json={"email": f"p{i}@mail.com"}).status_code for i in range(10)
    ]
    assert per_address[-1] == 429  # the fourth request above already used one of the ten


def test_forgot_and_reset_need_csrf(browser: Browser) -> None:
    bare = client_for(browser.app)
    assert bare.post(FORGOT, json={"email": EMAIL}).status_code == 403
    assert bare.post(RESET, json={"token": "x", "password": NEW_PASSWORD}).status_code == 403


def test_forgot_password_validates_the_address(browser: Browser) -> None:
    assert browser.client.post(FORGOT, json={"email": "not an email"}).status_code == 422
    assert browser.client.post(FORGOT, json={}).status_code == 422
