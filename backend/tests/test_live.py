"""Live training list API (spec feature 1 `live-training`): sessions, paths, `.ics`, tables."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock
from app.core.discovery import discover_seeds
from app.live.calendar_file import fold
from app.live.models import LiveRegistration, LiveSession, LiveSessionPrepItem
from app.roadmaps.models import Path
from app.trainers.models import Trainer

UPCOMING = [
    "first-github-repo",
    "js-qa",
    "sql-joins",
    "react-project-review",
    "python-data-qa",
]


def _slugs(client: TestClient, query: str = "") -> list[str]:
    response = client.get(f"/api/live/sessions{query}")
    assert response.status_code == 200
    return [item["slug"] for item in response.json()["items"]]


def _session(db: Session, slug: str = "first-github-repo") -> LiveSession:
    return db.scalars(select(LiveSession).where(LiveSession.slug == slug)).one()


def _new_session(db: Session, **overrides: Any) -> LiveSession:
    base = _session(db)
    values: dict[str, Any] = {
        "slug": "extra-session",
        "title_ar": "ج",
        "title_en": "Extra",
        "starts_at": clock.now() + timedelta(days=5),
        "duration_minutes": 30,
        "platform": "zoom",
        "join_url": "https://zoom.us/j/1",
        "trainer_id": base.trainer_id,
        "path_id": base.path_id,
        "created_at": clock.now(),
        "updated_at": clock.now(),
    } | overrides
    live = LiveSession(**values)
    db.add(live)
    db.flush()
    return live


def test_the_default_list_is_the_upcoming_sessions_signed_out(client: TestClient) -> None:
    assert _slugs(client) == UPCOMING
    body = client.get("/api/live/sessions").json()
    assert body["total"] == 5
    assert body["items"][0] == {
        "slug": "first-github-repo",
        "title": {"ar": "أول مستودع لك على GitHub", "en": "Your first GitHub repository"},
        "starts_at": "2026-10-20T15:30:00Z",
        "ends_at": "2026-10-20T16:15:00Z",
        "duration_minutes": 45,
        "platform": "zoom",
        "status": "upcoming",
        "has_recording": False,
        "path": {
            "slug": "web-development",
            "title": {"ar": "تطوير الويب", "en": "Web Development"},
        },
        "trainer": {
            "slug": "yousef-ali",
            "name": {"ar": "يوسف العلي", "en": "Yousef Ali"},
            "portrait": "p04",
            "photo_url": None,
        },
    }


def test_past_lists_ended_sessions_with_a_recording_newest_first(client: TestClient) -> None:
    assert _slugs(client, "?when=past") == ["excel-pivot-tables", "html-css-intro"]


def test_filters_by_path_and_trainer(client: TestClient) -> None:
    assert _slugs(client, "?path=data-analysis") == ["sql-joins", "python-data-qa"]
    assert _slugs(client, "?trainer=layla-haddad") == ["js-qa", "react-project-review"]
    assert _slugs(client, "?path=data-analysis&trainer=layla-haddad") == []


def test_an_unknown_path_or_trainer_is_an_empty_page(client: TestClient) -> None:
    for query in ("?path=nothing-here", "?trainer=nobody"):
        body = client.get(f"/api/live/sessions{query}").json()
        assert body["items"] == []
        assert body["total"] == 0


@pytest.mark.parametrize("query", ["when=x", "limit=0", "limit=101", "offset=-1", "path=Bad_Slug"])
def test_invalid_query_is_422_in_the_envelope(client: TestClient, query: str) -> None:
    response = client.get(f"/api/live/sessions?{query}")
    assert response.status_code == 422
    assert set(response.json()) == {"code", "message", "fields"}


def test_limit_and_offset_page_the_list(client: TestClient) -> None:
    assert _slugs(client, "?limit=2&offset=1") == ["js-qa", "sql-joins"]
    assert _slugs(client, "?limit=100") == UPCOMING


@pytest.mark.parametrize(
    ("offset", "status"),
    [
        (timedelta(minutes=10, seconds=1), "upcoming"),
        (timedelta(minutes=10), "starting_soon"),
        (timedelta(0), "live"),
        (-timedelta(minutes=45) + timedelta(seconds=1), "live"),
        (-timedelta(minutes=45), "ended"),
    ],
)
def test_status_at_the_boundaries(
    client: TestClient, db_session: Session, offset: timedelta, status: str
) -> None:
    """A 45-minute session whose start is `offset` after the frozen now."""
    _session(db_session).starts_at = clock.now() + offset
    db_session.flush()
    listed = client.get("/api/live/sessions?path=web-development&limit=100").json()["items"]
    found = [i for i in listed if i["slug"] == "first-github-repo"]
    if status == "ended":
        assert found == []
    else:
        assert found[0]["status"] == status


def test_the_card_has_no_ids_or_private_urls(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    for name in ("LiveSessionCard", "LivePathRef", "SessionTrainer"):
        assert schemas[name]["additionalProperties"] is False
        assert {"id", "join_url", "recording_url", "trainer_id"}.isdisjoint(
            schemas[name]["properties"]
        )


def test_a_photo_key_becomes_a_media_url(client: TestClient, db_session: Session) -> None:
    trainer = db_session.scalars(select(Trainer).where(Trainer.slug == "yousef-ali")).one()
    trainer.photo = "trainers/yousef.webp"
    db_session.flush()
    first = client.get("/api/live/sessions").json()["items"][0]
    assert first["trainer"]["photo_url"] == "https://picsum.photos/trainers/yousef.webp"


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


def test_the_statement_count_is_the_same_for_one_and_five_sessions(
    client: TestClient, engine: Engine
) -> None:
    with _count_statements(engine) as one:
        assert len(client.get("/api/live/sessions?limit=1").json()["items"]) == 1
    with _count_statements(engine) as five:
        assert len(client.get("/api/live/sessions").json()["items"]) == 5
    assert len(five) == len(one)


def test_the_paths_facet_lists_live_paths_with_sessions(
    client: TestClient, db_session: Session
) -> None:
    response = client.get("/api/live/paths")
    assert response.status_code == 200
    assert [p["slug"] for p in response.json()] == ["web-development", "data-analysis"]
    assert response.json()[0]["title"] == {"ar": "تطوير الويب", "en": "Web Development"}
    mobile = db_session.scalars(select(Path).where(Path.slug == "mobile-development")).one()
    assert mobile.status != "live"
    assert "mobile-development" not in [p["slug"] for p in response.json()]


def test_the_calendar_file_headers_and_body(client: TestClient) -> None:
    response = client.get("/api/live/sessions/first-github-repo/calendar.ics")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/calendar; charset=utf-8"
    assert response.headers["content-disposition"] == 'attachment; filename="first-github-repo.ics"'
    assert response.headers["x-content-type-options"] == "nosniff"
    body = response.text
    assert body.startswith("BEGIN:VCALENDAR\r\n")
    assert body.endswith("END:VCALENDAR\r\n")
    assert body.count("BEGIN:VEVENT") == 1
    for line in (
        "UID:first-github-repo@tadrij",
        "DTSTAMP:20261020T140000Z",
        "DTSTART:20261020T153000Z",
        "DTEND:20261020T161500Z",
        "SUMMARY:Your first GitHub repository",
        "DESCRIPTION:Yousef Ali on Zoom",
    ):
        assert f"\r\n{line}\r\n" in body
    assert "zoom.us" not in body
    assert "\n" not in body.replace("\r\n", "")


def test_the_calendar_file_language_and_errors(client: TestClient) -> None:
    arabic = client.get("/api/live/sessions/first-github-repo/calendar.ics?lang=ar")
    assert "SUMMARY:أول مستودع لك على GitHub" in arabic.text
    assert (
        client.get("/api/live/sessions/first-github-repo/calendar.ics?lang=fr").status_code == 422
    )
    for slug in ("no-such-session", "Bad_Slug", "a" * 80):
        response = client.get(f"/api/live/sessions/{slug}/calendar.ics")
        assert response.status_code == 404
        assert response.json()["code"] == "session_not_found"


def test_the_calendar_file_escapes_and_folds_the_title(
    client: TestClient, db_session: Session
) -> None:
    live = _session(db_session)
    live.title_en = "A, B; C\\D\nBEGIN:VEVENT " + "x" * 70
    db_session.flush()
    body = client.get("/api/live/sessions/first-github-repo/calendar.ics").text
    assert "\r\nBEGIN:VEVENT" not in body.replace("BEGIN:VEVENT\r\nUID", "", 1)
    unfolded = body.replace("\r\n ", "")
    assert "SUMMARY:A\\, B\\; C\\\\D\\nBEGIN:VEVENT " in unfolded
    assert all(len(line.encode()) <= 75 for line in body.split("\r\n"))


def test_folding_never_splits_a_multibyte_character() -> None:
    folded = fold("SUMMARY:" + "ي" * 100)
    lines = folded.split("\r\n ")
    assert all(len(line.encode()) <= 75 for line in folded.split("\r\n"))
    assert "".join(lines) == "SUMMARY:" + "ي" * 100


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    def snapshot() -> list[tuple[Any, ...]]:
        sessions = db_session.scalars(select(LiveSession).order_by(LiveSession.slug)).all()
        items = db_session.scalars(select(LiveSessionPrepItem).order_by(LiveSessionPrepItem.id))
        return [
            *((s.id, s.slug, s.starts_at, s.recording_url, s.topic_id) for s in sessions),
            *((i.id, i.session_id, i.position, i.text_en) for i in items),
        ]

    before = snapshot()
    for step in discover_seeds():
        step.run(db_session)
    assert snapshot() == before
    assert len(before) == 7 + 3


def _refused(db: Session, **overrides: Any) -> None:
    with pytest.raises(IntegrityError), db.begin_nested():
        _new_session(db, **overrides)


@pytest.mark.parametrize(
    "overrides",
    [
        {"duration_minutes": 4},
        {"duration_minutes": 481},
        {"platform": "meet"},
        {"join_url": "http://zoom.us/j/1"},
        {"recording_url": "http://example.com/v"},
        {"level": "essentials"},
        {"level": "expert", "topic_id": 1},
        {"slug": "Bad_Slug"},
        {"description_ar": "x"},
    ],
)
def test_the_database_refuses_invalid_sessions(
    db_session: Session, overrides: dict[str, Any]
) -> None:
    if overrides.get("topic_id") == 1:
        overrides = {**overrides, "topic_id": _session(db_session).topic_id}
    _refused(db_session, **overrides)


def test_the_database_accepts_the_duration_limits(db_session: Session) -> None:
    _new_session(db_session, slug="five", duration_minutes=5)
    _new_session(db_session, slug="long", duration_minutes=480)


def test_the_database_refuses_duplicate_prep_positions_and_registrations(
    db_session: Session,
) -> None:
    live = _session(db_session, "js-qa")
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(
            LiveSessionPrepItem(session_id=live.id, position=1, text_ar="a", text_en="a")
        )
        db_session.flush()
    account_id = db_session.scalar(
        text(
            "INSERT INTO account (email, display_name, password_hash, created_at)"
            " VALUES ('live@example.com', 'Live', 'x', now()) RETURNING id"
        )
    )
    now = datetime.fromisoformat("2026-10-20T10:00:00+00:00")
    db_session.add(LiveRegistration(session_id=live.id, account_id=account_id, created_at=now))
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(LiveRegistration(session_id=live.id, account_id=account_id, created_at=now))
        db_session.flush()


OCT = "from=2026-10-01T00:00:00Z&to=2026-11-01T00:00:00Z"


def _calendar(client: TestClient, query: str) -> Any:
    return client.get(f"/api/live/calendar?{query}")


def _utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_the_calendar_lists_the_october_sessions_in_order_signed_out(client: TestClient) -> None:
    response = _calendar(client, OCT)
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 7
    keys = [(i["starts_at"], i["slug"]) for i in items]
    assert keys == sorted(keys)
    assert set(items[0]) == set(client.get("/api/live/sessions").json()["items"][0])
    assert "zoom.us" not in response.text and "recording_url" not in response.text


def test_the_window_includes_from_and_excludes_to(client: TestClient, db_session: Session) -> None:
    start = _session(db_session).starts_at
    hour = timedelta(hours=1)
    included = _calendar(client, f"from={_utc(start)}&to={_utc(start + hour)}").json()["items"]
    assert [i["slug"] for i in included] == ["first-github-repo"]
    excluded = _calendar(client, f"from={_utc(start - hour)}&to={_utc(start)}").json()["items"]
    assert excluded == []


@pytest.mark.parametrize(
    "query",
    [
        "to=2026-11-01T00:00:00Z",
        "from=2026-10-01T00:00:00Z",
        "from=2026-10-01T00:00:00&to=2026-11-01T00:00:00Z",
        "from=2026-10-01T00:00:00Z&to=2026-11-01T00:00:00",
        "from=2026-10-01T00:00:00Z&to=2026-10-01T00:00:00Z",
        "from=2026-10-02T00:00:00Z&to=2026-10-01T00:00:00Z",
        "from=2026-10-01T00:00:00Z&to=2026-12-03T00:00:01Z",
        "from=x&to=y",
    ],
)
def test_a_bad_calendar_window_is_422_in_the_envelope(client: TestClient, query: str) -> None:
    response = _calendar(client, query)
    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"code", "message", "fields"}
    assert body["code"] == "validation_error"


def test_a_62_day_window_passes(client: TestClient) -> None:
    assert _calendar(client, "from=2026-10-01T00:00:00Z&to=2026-12-02T00:00:00Z").status_code == 200
