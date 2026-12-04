"""Live session detail, registration, the join window and recordings (spec feature 2)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.live.models import LiveRegistration, LiveSession
from tests.conftest import AppFactory, client_for, with_csrf

SESSION = "/api/live/sessions/js-qa"
REGISTRATION = f"{SESSION}/registration"
STUDENT = "nour@tadrij.example"
OTHER_STUDENT = "layla@tadrij.example"
JOIN_URL = "https://zoom.us/j/1000000004"
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")
HOUR = timedelta(minutes=60)

pytestmark = pytest.mark.usefixtures("no_seeded_registrations")


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Sign-in counters commit on their own connection: clear them around each test."""

    def clear() -> None:
        with engine.begin() as connection:
            connection.execute(
                delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
            )

    clear()
    yield
    clear()


@pytest.fixture
def browser(app_factory: AppFactory) -> TestClient:
    """A visitor's browser holding a CSRF token."""
    return with_csrf(client_for(app_factory()))


def _signed_in(app_factory: AppFactory, email: str = STUDENT) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


def _live(db: Session, slug: str = "js-qa") -> LiveSession:
    return db.scalars(select(LiveSession).where(LiveSession.slug == slug)).one()


def _starts_in(db: Session, offset: timedelta, slug: str = "js-qa") -> None:
    """Move the session so it starts `offset` after the frozen now (it lasts 60 minutes)."""
    _live(db, slug).starts_at = clock.now() + offset
    db.flush()


def test_the_detail_is_public_and_complete(client: TestClient) -> None:
    response = client.get(SESSION)
    assert response.status_code == 200
    body = response.json()
    assert body["viewer"] is None
    assert body["recording_url"] is None and body["recording_embed_url"] is None
    assert "join_url" not in body
    assert body["linked"]["path"]["slug"] == "web-development"
    assert body["linked"]["topic"]["slug"] == "javascript"
    assert body["linked"]["level"] == "essentials"
    assert body["description"]["en"]
    assert len(body["prepare"]) >= 1
    assert body["trainer"]["slug"] == "layla-haddad"
    assert set(body["trainer"]["role"]) == {"ar", "en"}
    assert isinstance(body["trainer"]["owner_of"], list)


def test_prepare_items_follow_their_position(client: TestClient, db_session: Session) -> None:
    from app.live.models import LiveSessionPrepItem

    first = db_session.scalars(
        select(LiveSessionPrepItem).join(LiveSession).where(LiveSession.slug == "js-qa")
    ).all()
    expected = [i.text_en for i in sorted(first, key=lambda i: i.position)]
    assert [p["en"] for p in client.get(SESSION).json()["prepare"]] == expected


@pytest.mark.parametrize("slug", ["no-such-session", "Bad_Slug", "x" * 65])
def test_an_unknown_or_malformed_slug_is_404(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/live/sessions/{slug}")
    assert response.status_code == 404
    assert response.json()["code"] == "session_not_found"


def test_a_garbage_or_expired_cookie_is_a_visitor(client: TestClient) -> None:
    client.cookies.set("tadrij_session", "garbage" * 8)
    response = client.get(SESSION)
    assert response.status_code == 200
    assert response.json()["viewer"] is None


def test_registering_needs_a_signed_in_student_and_csrf(
    browser: TestClient, app_factory: AppFactory
) -> None:
    response = browser.put(REGISTRATION)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)
    assert browser.delete(REGISTRATION).status_code == 401
    signed = _signed_in(app_factory)
    del signed.headers["X-CSRF-Token"]
    for call in (signed.put, signed.delete):
        response = call(REGISTRATION)
        assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_registration_is_idempotent_and_stores_one_row(
    app_factory: AppFactory, db_session: Session
) -> None:
    student = _signed_in(app_factory)
    first = student.put(REGISTRATION)
    assert (first.status_code, first.json()) == (
        201,
        {"registered": True, "join_url": None, "can_join": False},
    )
    second = student.put(REGISTRATION)
    assert (second.status_code, second.json()) == (200, first.json())
    count = db_session.scalar(
        select(func.count(LiveRegistration.id)).where(
            LiveRegistration.session_id == _live(db_session).id
        )
    )
    assert count == 1
    assert student.get(SESSION).json()["viewer"] == first.json()


def test_cancelling_is_idempotent_and_only_touches_my_row(
    app_factory: AppFactory, db_session: Session
) -> None:
    mine, theirs = _signed_in(app_factory), _signed_in(app_factory, OTHER_STUDENT)
    mine.put(REGISTRATION)
    theirs.put(REGISTRATION)
    assert mine.delete(REGISTRATION).status_code == 204
    assert mine.delete(REGISTRATION).status_code == 204
    assert mine.get(SESSION).json()["viewer"]["registered"] is False
    assert theirs.get(SESSION).json()["viewer"]["registered"] is True


def test_an_unknown_session_is_404_for_writes(app_factory: AppFactory) -> None:
    student = _signed_in(app_factory)
    for call in (student.put, student.delete):
        response = call("/api/live/sessions/nothing-here/registration")
        assert (response.status_code, response.json()["code"]) == (404, "session_not_found")


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_an_ended_session_refuses_registration_changes(
    app_factory: AppFactory, db_session: Session, method: str
) -> None:
    student = _signed_in(app_factory)
    student.put(REGISTRATION)
    _starts_in(db_session, -HOUR)  # ends exactly now
    response = student.request(method, REGISTRATION)
    assert response.status_code == 409
    assert response.json()["code"] == "session_ended"


WINDOW = [
    (timedelta(minutes=10, seconds=1), False),
    (timedelta(minutes=10), True),
    (timedelta(0), True),
    (-HOUR + timedelta(seconds=1), True),
    (-HOUR, False),
]


@pytest.mark.parametrize(("offset", "open_now"), WINDOW)
def test_the_join_link_is_only_for_the_registered_student_in_the_window(
    app_factory: AppFactory, db_session: Session, offset: timedelta, open_now: bool
) -> None:
    registered = _signed_in(app_factory)
    registered.put(REGISTRATION)
    unregistered = _signed_in(app_factory, OTHER_STUDENT)
    visitor = client_for(app_factory())
    _starts_in(db_session, offset)
    expected = {
        "registered": True,
        "join_url": JOIN_URL if open_now else None,
        "can_join": open_now,
    }
    assert registered.get(SESSION).json()["viewer"] == expected
    for other in (unregistered, visitor):
        assert JOIN_URL not in other.get(SESSION).text
    if offset > -HOUR:  # registering inside the window returns the link at once
        again = registered.put(REGISTRATION)
        assert again.json() == expected
        assert JOIN_URL not in unregistered.get(SESSION).text


def test_registering_inside_the_window_returns_the_link(
    app_factory: AppFactory, db_session: Session
) -> None:
    _starts_in(db_session, timedelta(minutes=5))
    response = _signed_in(app_factory).put(REGISTRATION)
    assert (response.status_code, response.json()) == (
        201,
        {"registered": True, "join_url": JOIN_URL, "can_join": True},
    )


def test_an_invalid_stored_join_link_is_never_returned(
    app_factory: AppFactory, db_session: Session
) -> None:
    student = _signed_in(app_factory)
    student.put(REGISTRATION)
    db_session.execute(
        update(LiveSession)
        .where(LiveSession.slug == "js-qa")
        .values(join_url="https://10.0.0.1/j/1", starts_at=clock.now())
    )
    viewer = student.get(SESSION).json()["viewer"]
    assert viewer == {"registered": True, "join_url": None, "can_join": False}


def test_a_seeded_recording_embeds_on_the_privacy_domain(client: TestClient) -> None:
    body = client.get("/api/live/sessions/html-css-intro").json()
    assert body["status"] == "ended"
    assert body["recording_url"].startswith("https://www.youtube-nocookie.com/embed/")
    assert body["recording_embed_url"] == body["recording_url"]


@pytest.mark.parametrize(
    ("stored", "embed"),
    [
        (
            "https://www.youtube.com/watch?v=abc123XYZ_-",
            "https://www.youtube-nocookie.com/embed/abc123XYZ_-",
        ),
        ("https://youtu.be/abc123XYZ_-", "https://www.youtube-nocookie.com/embed/abc123XYZ_-"),
        (
            "https://www.youtube.com/embed/abc123XYZ_-",
            "https://www.youtube-nocookie.com/embed/abc123XYZ_-",
        ),
        ("https://vimeo.com/123456789", "https://player.vimeo.com/video/123456789"),
        ("https://player.vimeo.com/video/123456789", "https://player.vimeo.com/video/123456789"),
        ("https://vimeo.com/not-a-number", None),
        ("https://www.youtube.com/watch?v=bad%20id", None),
        ("https://www.youtube.com/watch", None),
        ("https://example.com/video/123", None),
    ],
)
def test_the_embed_url_forms_and_refusals(
    client: TestClient, db_session: Session, stored: str, embed: str | None
) -> None:
    _live(db_session, "html-css-intro").recording_url = stored
    db_session.flush()
    body = client.get("/api/live/sessions/html-css-intro").json()
    assert body["recording_url"] == stored
    assert body["recording_embed_url"] == embed


def test_a_provider_host_outside_the_allowed_hosts_gives_no_embed(
    app_factory: AppFactory, db_session: Session
) -> None:
    _live(db_session, "html-css-intro").recording_url = "https://vimeo.com/123456789"
    db_session.flush()
    app = app_factory(media_allowed_hosts="www.youtube-nocookie.com")
    body = client_for(app).get("/api/live/sessions/html-css-intro").json()
    assert body["recording_embed_url"] is None


def test_no_recording_is_returned_before_the_end(client: TestClient, db_session: Session) -> None:
    _live(db_session).recording_url = "https://youtu.be/abc123XYZ_-"
    db_session.flush()
    body = client.get(SESSION).json()
    assert body["recording_url"] is None and body["recording_embed_url"] is None


def test_the_response_schemas_forbid_extra_fields(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    for name in ("LiveSessionDetail", "RegistrationState", "SessionTrainerDetail", "SessionLinked"):
        assert schemas[name]["additionalProperties"] is False
        assert "account_id" not in schemas[name]["properties"]


@contextmanager
def _count_statements(engine: Engine) -> Iterator[list[str]]:
    seen: list[str] = []

    def record(*args: Any) -> None:
        if "SAVEPOINT" not in args[2]:
            seen.append(args[2])

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_the_statement_count_does_not_grow_with_prep_items(
    client: TestClient, engine: Engine
) -> None:
    counts = []
    for slug in ("js-qa", "first-github-repo"):
        with _count_statements(engine) as seen:
            assert client.get(f"/api/live/sessions/{slug}").status_code == 200
        counts.append(len(seen))
    assert counts[0] == counts[1]
