"""Shared helpers of the account-email tests: a browser with a memory mailer, mail reading and
the rate-limit bucket cleanup (counters commit on their own connection). The `browser` and
`fresh_buckets` fixtures are registered in `tests/conftest.py`; the test modules ask for
`fresh_buckets` with `pytestmark`."""

import re
from collections.abc import Iterator
from email.message import EmailMessage
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete

from app.contact.mailer import MailUnavailableError, MemoryMailer
from app.core.models import RateLimitCounter
from tests.conftest import AppFactory, client_for, with_csrf

PASSWORD = "correct horse battery"
BUCKETS = (
    "sign-up",
    "sign-in",
    "sign-in-email",
    "verify-email",
    "resend-verification",
    "forgot-password",
    "forgot-password-email",
    "reset-password",
    "google-start",
    "google-callback",
)


class DownMailer:
    """A mailer whose relay is unreachable."""

    def send(self, message: EmailMessage) -> None:
        raise MailUnavailableError


def _clear(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture
def fresh_buckets(engine: Engine) -> Iterator[None]:
    """No auth attempts counted in the frozen minute, before and after the test."""
    _clear(engine)
    yield
    _clear(engine)


class Browser:
    """A browser holding a CSRF token, and the app's memory mailer."""

    def __init__(self, app_factory: AppFactory, **settings: Any) -> None:
        self.app = app_factory(**settings)
        self.mailer = MemoryMailer()
        self.app.state.mailer = self.mailer
        self.client: TestClient = with_csrf(client_for(self.app))

    def fresh(self) -> "Browser":
        """A browser with its own cookies on the same app and mailer."""
        other = object.__new__(Browser)
        other.app, other.mailer, other.client = self.app, self.mailer, self.another()
        return other

    def another(self) -> TestClient:
        """A second browser of the same app (its own cookies)."""
        return with_csrf(client_for(self.app))

    def sign_up(self, email: str = "nour@mail.com", client: TestClient | None = None) -> None:
        """Sign up `email` with `PASSWORD` in `client` (default: this browser)."""
        response = (client or self.client).post(
            "/api/auth/sign-up",
            json={"display_name": "Nour", "email": email, "password": PASSWORD},
        )
        assert response.status_code == 201

    def viewer(self, client: TestClient | None = None) -> dict[str, Any] | None:
        """The `viewer` object as `client` sees it."""
        viewer: dict[str, Any] | None = (client or self.client).get("/api/viewer").json()["viewer"]
        return viewer

    def token_in_last_mail(self) -> str:
        """The token of the link in the most recent mail."""
        body = self.mailer.sent[-1].get_content()
        found = re.search(r"token=([\w.-]+)", body)
        assert found is not None
        return found.group(1)


@pytest.fixture
def browser(app_factory: AppFactory) -> Browser:
    """A fresh browser and mailer; the default settings of the test app."""
    return Browser(app_factory)
