"""POST /api/contact (spec feature `contact`): validation, the email the team gets, abuse limits."""

import json
from collections.abc import Callable, Iterator
from email import message_from_bytes, policy
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete

from app.contact.mailer import MemoryMailer, SmtpMailer
from app.core.app_factory import create_app
from app.core.models import RateLimitCounter
from app.core.settings import UnsafeConfigurationError
from tests.conftest import AppFactory, client_for, make_settings, with_csrf
from tests.test_settings import production

TEAM = "team@tadrij.org"
SENDER = "no-reply@tadrij.org"
VALID: dict[str, Any] = {
    "name": "Lina Haddad",
    "email": "lina@example.org",
    "subject": "technical",
    "message": "The map does not load on my phone.",
    "language": "en",
}
Built = tuple[FastAPI, TestClient, MemoryMailer]


@pytest.fixture(autouse=True)
def clean_buckets(engine: Engine) -> Iterator[None]:
    """Rate-limit rows really commit, so each test starts and ends without `contact` hits."""

    def clear() -> None:
        with engine.begin() as connection:
            connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket == "contact"))

    clear()
    yield None
    clear()


@pytest.fixture
def build(app_factory: AppFactory) -> Callable[..., Built]:
    """`build(**settings)`: an app, a client holding a CSRF token, and its memory mailer."""
    apps: list[FastAPI] = []

    def make(**overrides: Any) -> Built:
        app = app_factory(contact_email=TEAM, mail_from=SENDER, **overrides)
        apps.append(app)
        mailer = MemoryMailer()
        app.state.mailer = mailer
        return app, with_csrf(client_for(app)), mailer

    return make


@pytest.fixture
def sent(build: Callable[..., Built]) -> tuple[TestClient, MemoryMailer]:
    _, client, mailer = build()
    return client, mailer


def _post(client: TestClient, **changes: Any) -> Any:
    return client.post("/api/contact", json={**VALID, **changes})


def test_a_valid_message_is_emailed_to_the_team_with_the_sender_as_reply_address(
    sent: tuple[TestClient, MemoryMailer],
) -> None:
    client, mailer = sent
    response = _post(client)
    assert (response.status_code, response.json()) == (200, {"status": "sent"})
    (email,) = mailer.sent
    assert email["To"] == TEAM
    assert email["From"] == f"Tadrij contact form <{SENDER}>"
    assert email["Reply-To"] == "Lina Haddad <lina@example.org>"
    assert email["Subject"] == "[Tadrij] Technical problem from Lina Haddad"
    assert email["Message-ID"].endswith("@tadrij.org>")
    assert email["Date"] == "Tue, 20 Oct 2026 14:00:00 +0000"
    body = email.get_content()
    assert "Language: English" in body
    assert "Sent at: 2026-10-20T17:00:00+03:00" in body
    assert body.endswith("\n\nThe map does not load on my phone.\n")


def test_arabic_text_survives_the_email(sent: tuple[TestClient, MemoryMailer]) -> None:
    client, mailer = sent
    _post(client, name="ليلى", message="أريد أن أصبح مدرّباً في مسار", language="ar")
    (email,) = mailer.sent
    wire = message_from_bytes(email.as_bytes(), policy=policy.default)
    assert wire["Reply-To"].addresses[0].display_name == "ليلى"
    assert isinstance(wire, EmailMessage)
    assert "أريد أن أصبح مدرّباً في مسار" in wire.get_content()
    assert "Language: Arabic" in wire.get_content()


def test_language_defaults_to_arabic(sent: tuple[TestClient, MemoryMailer]) -> None:
    client, mailer = sent
    payload = {k: v for k, v in VALID.items() if k != "language"}
    assert client.post("/api/contact", json=payload).status_code == 200
    assert "Language: Arabic" in mailer.sent[0].get_content()


def test_the_message_is_not_stored_or_logged(
    sent: tuple[TestClient, MemoryMailer], capsys: pytest.CaptureFixture[str]
) -> None:
    client, _ = sent
    capsys.readouterr()
    _post(client)
    output = capsys.readouterr().out
    assert "lina@example.org" not in output
    assert "Lina Haddad" not in output
    assert "does not load" not in output


def test_without_a_csrf_token_nothing_is_sent(build: Callable[..., Built]) -> None:
    app, _, mailer = build()
    response = client_for(app).post("/api/contact", json=VALID)
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"
    assert mailer.sent == []


def test_get_is_not_allowed(sent: tuple[TestClient, MemoryMailer]) -> None:
    assert sent[0].get("/api/contact").status_code == 405


def test_an_oversize_body_is_refused(build: Callable[..., Built]) -> None:
    _, client, mailer = build(max_request_bytes=1024)
    response = client.post("/api/contact", content=json.dumps({**VALID, "message": "x" * 2000}))
    assert response.status_code == 413
    assert response.json()["code"] == "payload_too_large"
    assert mailer.sent == []


def test_an_unknown_field_is_refused(sent: tuple[TestClient, MemoryMailer]) -> None:
    client, mailer = sent
    response = _post(client, to="someone@else.org")
    assert response.status_code == 422
    assert response.json()["fields"] == {"to": "invalid"}
    assert mailer.sent == []


def _email_of_length(length: int) -> str:
    """A valid address of exactly `length` characters (local part 64, then long labels)."""
    labels = ["b" * 60] * 3
    last = "c" * (length - 64 - 1 - sum(len(label) + 1 for label in labels))
    return "a" * 64 + "@" + ".".join([*labels, last])


@pytest.mark.parametrize(
    ("changes", "field", "reason"),
    [
        ({"name": "x" * 81}, "name", "too_long"),
        ({"name": "   "}, "name", "too_short"),
        ({"name": "Lina\r\nBcc: victim@else.org"}, "name", "invalid_format"),
        ({"name": "Lina\nHaddad"}, "name", "invalid_format"),
        ({"name": "Ali\u2028Bcc: v@x.org"}, "name", "invalid_format"),
        ({"name": "Ali\u2029Bcc: v@x.org"}, "name", "invalid_format"),
        ({"name": "=?utf-8?q?Bcc=3A_x?="}, "name", "invalid_format"),
        ({"email": _email_of_length(255)}, "email", "too_long"),
        ({"email": "a" * 65 + "@tadrij.org"}, "email", "invalid_format"),
        ({"email": "lina@example.org\r\nBcc: victim@else.org"}, "email", "invalid_format"),
        ({"email": "a@b@tadrij.org"}, "email", "invalid_format"),
        ({"email": "lina@tadrij"}, "email", "invalid_format"),
        ({"email": "li na@tadrij.org"}, "email", "invalid_format"),
        ({"email": "a,b@x.org"}, "email", "invalid_format"),
        ({"email": "a<b>@x.org"}, "email", "invalid_format"),
        ({"email": "lina@exa>mple.org"}, "email", "invalid_format"),
        ({"email": "lina\u2028@tadrij.org"}, "email", "invalid_format"),
        ({"email": "lina@" + "d" * 64 + ".org"}, "email", "invalid_format"),
        ({"email": "lina@x..org"}, "email", "invalid_format"),
        ({"email": "lina@x_y.org"}, "email", "invalid_format"),
        ({"email": "lina@\u0661\u200f.org"}, "email", "invalid_format"),
        ({"subject": "billing"}, "subject", "invalid_choice"),
        ({"message": "123456789"}, "message", "too_short"),
        ({"message": "  12345678  "}, "message", "too_short"),
        ({"message": "x" * 4001}, "message", "too_long"),
        ({"message": "hello\x00 there, friend"}, "message", "invalid_format"),
        ({"language": "fr"}, "language", "invalid_choice"),
    ],
)
def test_an_invalid_field_is_refused_and_nothing_is_sent(
    sent: tuple[TestClient, MemoryMailer], changes: dict[str, Any], field: str, reason: str
) -> None:
    client, mailer = sent
    response = _post(client, **changes)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"] == {field: reason}
    assert mailer.sent == []


def test_missing_fields_are_named(sent: tuple[TestClient, MemoryMailer]) -> None:
    response = sent[0].post("/api/contact", json={})
    assert response.json()["fields"] == {
        "name": "missing",
        "email": "missing",
        "subject": "missing",
        "message": "missing",
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "x" * 80},
        {"email": _email_of_length(254)},
        {"email": "a" * 64 + "@tadrij.org"},
        {"email": "lina.o'neil+contact@sub-domain.tadrij.org"},
        {"email": "lina@" + "d" * 63 + ".org"},
        {"message": "1234567890"},
        {"message": "x" * 4000},
        {"message": "line one\r\nline two\tindented"},
    ],
)
def test_boundary_values_are_accepted(
    sent: tuple[TestClient, MemoryMailer], changes: dict[str, Any]
) -> None:
    client, mailer = sent
    assert _post(client, **changes).status_code == 200
    assert len(mailer.sent) == 1


@pytest.mark.parametrize(
    ("domain", "ascii_domain"),
    [("xé.org", "xn--x-bga.org"), ("مثال.كوم", "xn--mgbh0fb.xn--fhbei")],
)
def test_an_internationalised_domain_is_sent_as_punycode(
    sent: tuple[TestClient, MemoryMailer], domain: str, ascii_domain: str
) -> None:
    client, mailer = sent
    assert _post(client, email=f"lina@{domain}").status_code == 200
    (email,) = mailer.sent
    wire = message_from_bytes(email.as_bytes(), policy=policy.default)
    assert wire["Reply-To"] == f"Lina Haddad <lina@{ascii_domain}>"
    assert isinstance(wire, EmailMessage)
    assert f"Email: lina@{ascii_domain}\r\n" in wire.get_content()


def test_a_message_of_four_thousand_characters_arrives_whole(
    sent: tuple[TestClient, MemoryMailer],
) -> None:
    client, mailer = sent
    _post(client, message="ي" * 4000)
    assert ("ي" * 4000) in mailer.sent[0].get_content()


def test_the_sixth_message_in_a_minute_is_throttled(sent: tuple[TestClient, MemoryMailer]) -> None:
    client, mailer = sent
    assert [_post(client).status_code for _ in range(5)] == [200] * 5
    refused = _post(client)
    assert refused.json()["code"] == "rate_limited"
    assert int(refused.headers["retry-after"]) >= 1
    assert len(mailer.sent) == 5


def test_a_mail_failure_is_a_503_that_keeps_internals_and_text_out_of_the_log(
    build: Callable[..., Built], capsys: pytest.CaptureFixture[str]
) -> None:
    app, client, _ = build(smtp_host="127.0.0.1", smtp_port=1, smtp_timeout_seconds=1)
    app.state.mailer = SmtpMailer(app.state.settings)
    capsys.readouterr()
    response = _post(client)
    assert response.status_code == 503
    assert response.json() == {
        "code": "mail_unavailable",
        "message": "We could not send your message right now. Please try again later.",
        "fields": {},
    }
    output = capsys.readouterr().out
    (line,) = [
        json.loads(raw)
        for raw in output.splitlines()
        if raw.strip() and json.loads(raw)["logger"] == "tadrij.contact"
    ]
    assert line["request_id"]
    assert "ConnectionRefusedError" in line["msg"]
    for private in ("lina@example.org", "Lina Haddad", "does not load", "technical"):
        assert private not in output


def test_the_outbox_backend_writes_one_readable_eml(
    app_factory: AppFactory, tmp_path: Path
) -> None:
    app = app_factory(
        contact_email=TEAM,
        mail_from=SENDER,
        mail_backend="outbox",
        mail_outbox_dir=str(tmp_path / "outbox"),
    )
    client = with_csrf(client_for(app))
    assert _post(client).status_code == 200
    (file,) = (tmp_path / "outbox").glob("*.eml")
    wire = message_from_bytes(file.read_bytes(), policy=policy.default)
    assert wire["Reply-To"] == "Lina Haddad <lina@example.org>"
    assert wire["To"] == TEAM


@pytest.mark.parametrize(
    ("key", "overrides"),
    [
        ("MAIL_BACKEND", {"mail_backend": "memory"}),
        ("MAIL_BACKEND", {"mail_backend": "outbox"}),
        ("SMTP_SECURITY", {"smtp_security": "none"}),
        ("MAIL_FROM", {"mail_from": "no-reply@tadrij.example"}),
        ("MAIL_FROM", {"mail_from": "no-reply@example.com"}),
        ("SMTP_PASSWORD", {"smtp_username": "mailer"}),
    ],
)
def test_production_refuses_unsafe_mail_settings(key: str, overrides: dict[str, Any]) -> None:
    with pytest.raises(UnsafeConfigurationError) as refused:
        create_app(make_settings(**production(**overrides)))
    assert key in str(refused.value)
    for value in overrides.values():
        assert str(value) not in str(refused.value) or str(value) in key


def test_production_starts_without_a_relay() -> None:
    assert create_app(make_settings(**production(smtp_host=""))) is not None


def test_smtp_without_a_relay_answers_mail_unavailable(app_factory: AppFactory) -> None:
    app = app_factory(contact_email=TEAM, mail_from=SENDER, mail_backend="smtp", smtp_host="")
    response = _post(with_csrf(client_for(app)))
    assert response.status_code == 503
    assert response.json()["code"] == "mail_unavailable"


def test_production_accepts_a_real_smtp_configuration() -> None:
    settings = make_settings(**production(smtp_username="mailer", smtp_password="s3cret-value"))
    assert create_app(settings) is not None


@pytest.mark.parametrize("seconds", [0, 31])
def test_the_smtp_timeout_must_be_one_to_thirty_seconds(seconds: int) -> None:
    with pytest.raises(ValueError, match="smtp_timeout_seconds"):
        make_settings(smtp_timeout_seconds=seconds)


@pytest.mark.parametrize("seconds", [1, 30])
def test_the_smtp_timeout_bounds_are_accepted(seconds: int) -> None:
    assert make_settings(smtp_timeout_seconds=seconds).smtp_timeout_seconds == seconds
