"""Owner live sessions, feature `schedule`: options, list, schedule, edit and cancel (O05)."""

from collections.abc import Callable
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core import clock
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.live.models import LiveRegistration, LiveSession
from app.owner_live import service
from app.owner_live.schemas import OwnerLiveScheduleBody
from app.owner_live.service import slug_for
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"
DATA = "data-analysis"
BASE = f"/api/owner/paths/{WEB}/live"
SESSIONS = f"{BASE}/sessions"
ERROR_KEYS = {"code", "message", "fields"}
# The frozen clock is 2026-10-20 17:00 in Amman.
FUTURE = {"date": "2026-11-04", "time": "19:00"}
ZOOM = "https://zoom.us/j/123456789"


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


@pytest.fixture
def sign_in(app_factory: AppFactory) -> Callable[[str | None], TestClient]:
    """A client of the app, signed in as the demo person (None stays a visitor)."""
    app = app_factory()

    def make(who: str | None) -> TestClient:
        client = with_csrf(client_for(app))
        if who is not None:
            response = client.post(
                "/api/auth/sign-in",
                json={
                    "email": f"{who}@tadrij.example",
                    "password": get_settings().demo_account_password,
                },
            )
            assert response.status_code == 200, response.text
            with_csrf(client)
        return client

    return make


def _body(**changes: object) -> dict[str, object]:
    body: dict[str, object] = {
        "title": "React project review",
        **FUTURE,
        "duration_minutes": 60,
        "platform": "zoom",
        "join_url": ZOOM,
        **changes,
    }
    return body


def _create(client: TestClient, **changes: object) -> dict[str, object]:
    response = client.post(SESSIONS, json=_body(**changes))
    assert response.status_code == 201, response.text
    created: dict[str, object] = response.json()
    return created


def _topics(client: TestClient) -> list[dict[str, object]]:
    topics: list[dict[str, object]] = client.get(f"{BASE}/options").json()["topics"]
    return topics


def _refused(response: object, code: str, field: str | None = None) -> None:
    status = response.status_code  # type: ignore[attr-defined]
    body = response.json()  # type: ignore[attr-defined]
    assert status in (409, 422), body
    assert body["code"] == code or code in body["fields"].values(), body
    if field is not None:
        assert field in body["fields"], body


# --- access -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "suffix"),
    [
        ("get", "/options"),
        ("get", "/sessions"),
        ("post", "/sessions"),
        ("patch", "/sessions/js-qa"),
        ("delete", "/sessions/js-qa"),
    ],
)
def test_every_route_refuses_everyone_but_the_owner_and_an_admin(
    sign_in: Callable[[str | None], TestClient], method: str, suffix: str
) -> None:
    body = {"title": "x"} if method in ("post", "patch") else None
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        response = sign_in(who).request(method, BASE + suffix, json=body)
        assert response.status_code == status, (who, response.text)
        assert set(response.json()) == ERROR_KEYS


def test_the_owner_and_an_admin_may_list(sign_in: Callable[[str | None], TestClient]) -> None:
    assert sign_in("layla").get(SESSIONS).status_code == 200
    assert sign_in("muna").get(SESSIONS).status_code == 200


def test_writes_without_a_csrf_token_are_refused(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    client.post(
        "/api/auth/sign-in",
        json={"email": "layla@tadrij.example", "password": get_settings().demo_account_password},
    )
    assert client.post(SESSIONS, json=_body()).status_code == 403


def test_a_session_of_another_path_is_not_found(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    sara = sign_in("sara")
    for method in ("patch", "delete"):
        response = sara.request(
            method, f"/api/owner/paths/{DATA}/live/sessions/js-qa", json={"title": "x"}
        )
        assert response.status_code == 404
        assert response.json()["code"] == "session_not_found"


# --- options ----------------------------------------------------------------------------


def test_options_list_topic_nodes_in_route_order_with_their_levels(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    topics = _topics(sign_in("layla"))
    route = db_session.scalars(
        select(Topic.slug)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == WEB, Topic.kind == "topic")
        .order_by(Topic.step, Topic.step_position)
    ).all()
    assert [t["slug"] for t in topics] == list(route)
    assert any(t["levels"] for t in topics)
    assert set(topics[0]) == {"slug", "title", "levels"}


def test_options_cost_the_same_statements_for_every_path(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    assert _statements(db_session, lambda: sign_in("layla").get(f"{BASE}/options")) == _statements(
        db_session, lambda: sign_in("sara").get(f"/api/owner/paths/{DATA}/live/options")
    )


def _statements(db: Session, call: Callable[[], object]) -> int:
    seen: list[object] = []
    bind = db.get_bind()

    def record(*args: object) -> None:
        seen.append(args[2])

    event.listen(bind, "before_cursor_execute", record)
    try:
        call()
    finally:
        event.remove(bind, "before_cursor_execute", record)
    return len(seen)


# --- schedule ---------------------------------------------------------------------------


def test_scheduling_creates_a_public_session_without_its_join_link(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    topic = next(t for t in _topics(layla) if t["levels"])
    level = topic["levels"][0]  # type: ignore[index]
    created = _create(layla, topic=topic["slug"], level=level)
    assert created["slug"] == "react-project-review-2026-11-04"
    assert (created["date"], created["time"], created["status"]) == (
        "2026-11-04",
        "19:00",
        "upcoming",
    )
    assert created["starts_at"] == "2026-11-04T16:00:00Z"
    assert created["topic"] == {"slug": topic["slug"], "title": topic["title"]}
    assert created["level"] == level
    assert created["registrations"] == 0
    assert created["join_url"] == ZOOM
    stored = db_session.scalars(
        select(LiveSession).where(LiveSession.slug == created["slug"])
    ).one()
    owner = db_session.scalar(select(Path.owner_id).where(Path.slug == WEB))
    assert stored.trainer_id == owner
    public = sign_in(None)
    cards = public.get("/api/live/sessions?limit=50").json()["items"]
    assert created["slug"] in [c["slug"] for c in cards]
    assert "join_url" not in str(
        public.get(f"/api/live/sessions/{created['slug']}").json()["viewer"]
    )
    window = "from=2026-11-01T00:00:00Z&to=2026-11-10T00:00:00Z"
    calendar = public.get(f"/api/live/calendar?{window}").json()["items"]
    assert created["slug"] in [c["slug"] for c in calendar]
    assert "join_url" not in cards[0]


def test_a_second_session_with_the_same_title_and_day_gets_a_numbered_slug(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    _create(layla)
    assert _create(layla)["slug"] == "react-project-review-2026-11-04-2"


def _race_scheduling(engine: Engine, collisions: int) -> tuple[str | None, list[str]]:
    """Schedule through the service in session A while session B commits a session with the
    slug A just chose, right before each of A's first `collisions` inserts. Returns the slug A
    got (None when refused) and the slugs B committed. Committed rows are deleted afterwards."""
    body = OwnerLiveScheduleBody.model_validate(_body())
    prefix = slug_for(body.title, body.date, ())
    planted: list[str] = []
    first, second = Session(engine), Session(engine)
    path_id, trainer_id = first.execute(
        select(Path.id, Path.owner_id).where(Path.slug == WEB)
    ).one()
    first.rollback()

    def plant_a_rival(conn: object, cursor: object, statement: str, *rest: object) -> None:
        if not statement.startswith("INSERT INTO live_sessions") or len(planted) >= collisions:
            return
        taken = set(
            second.scalars(select(LiveSession.slug).where(LiveSession.slug.like(f"{prefix}%")))
        )
        rival = slug_for(body.title, body.date, taken)
        now = clock.now()
        second.add(
            LiveSession(
                slug=rival,
                title_ar="rival",
                title_en="rival",
                starts_at=now + timedelta(days=15),
                duration_minutes=60,
                platform="zoom",
                join_url=ZOOM,
                trainer_id=trainer_id,
                path_id=path_id,
                created_at=now,
                updated_at=now,
            )
        )
        second.commit()
        planted.append(rival)

    event.listen(first.connection(), "before_cursor_execute", plant_a_rival)
    try:
        try:
            got: str | None = service.schedule(first, path_id, body, clock.now()).slug
            first.commit()
        except ApiError as refused:
            first.rollback()
            got = None
            assert refused.code == "slug_conflict"
        return got, planted
    finally:
        first.close()
        second.close()
        with engine.begin() as connection:
            connection.execute(delete(LiveSession).where(LiveSession.slug.like(f"{prefix}%")))


def test_a_slug_taken_between_the_read_and_the_insert_is_retried(engine: Engine) -> None:
    """A real concurrent create takes the slug A chose; A hits the unique index and takes -2."""
    got, planted = _race_scheduling(engine, collisions=1)
    assert planted == ["react-project-review-2026-11-04"]
    assert got == "react-project-review-2026-11-04-2"


def test_a_slug_that_stays_taken_gives_409_after_five_attempts(engine: Engine) -> None:
    """Every attempt loses the race: the fifth refusal becomes 409 slug_conflict."""
    got, planted = _race_scheduling(engine, collisions=10)
    assert got is None
    assert len(planted) == 5


def test_slugs_are_ascii_words_with_the_date() -> None:
    assert slug_for("جلسة", date(2026, 1, 2), ()) == "session-2026-01-02"
    long = slug_for("a" * 120, date(2026, 1, 2), {"x"})
    assert len(long) <= 64


def test_title_boundaries(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    _create(layla, title="t" * 120)
    for title in ("t" * 121, "   ", ""):
        assert layla.post(SESSIONS, json=_body(title=title)).status_code == 422


def test_duration_boundaries(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    _create(layla, duration_minutes=5, title="five")
    _create(layla, duration_minutes=480, title="long")
    for minutes in (4, 481):
        response = layla.post(SESSIONS, json=_body(duration_minutes=minutes))
        assert response.status_code == 422
        assert "duration_minutes" in response.json()["fields"]


def test_join_link_rules(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    prefix = "https://zoom.us/"
    _create(layla, join_url=prefix + "1" * (2048 - len(prefix)), title="a")
    _create(layla, join_url="https://us02web.zoom.us/j/1", title="b")
    too_long = layla.post(SESSIONS, json=_body(join_url=prefix + "1" * (2049 - len(prefix))))
    assert too_long.status_code == 422
    assert "join_url" in too_long.json()["fields"]
    for url in ("http://zoom.us/j/1", "https://10.0.0.1/j/1", "https://a@zoom.us/j/1"):
        response = layla.post(SESSIONS, json=_body(join_url=url))
        assert response.status_code == 422, url
        assert "join_url" in response.json()["fields"], url
    _refused(
        layla.post(SESSIONS, json=_body(join_url="https://teams.microsoft.com/l/x")),
        "join_url_host_mismatch",
        "join_url",
    )
    _refused(
        layla.post(SESSIONS, json=_body(platform="teams", join_url=ZOOM)),
        "join_url_host_mismatch",
        "join_url",
    )
    _create(layla, platform="teams", join_url="https://teams.live.com/meet/1", title="c")


def test_topic_and_level_rules(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    _refused(layla.post(SESSIONS, json=_body(level="essentials")), "level_needs_topic", "level")
    _refused(layla.post(SESSIONS, json=_body(topic="nope")), "topic_not_found", "topic")
    _refused(layla.post(SESSIONS, json=_body(topic="python")), "topic_not_found", "topic")
    topics = _topics(layla)
    partial = next(t for t in topics if len(t["levels"]) < 3)  # type: ignore[arg-type]
    missing = next(
        lv
        for lv in ("essentials", "practitioner", "mastery")
        if lv not in partial["levels"]  # type: ignore[operator]
    )
    _refused(
        layla.post(SESSIONS, json=_body(topic=partial["slug"], level=missing)),
        "level_not_available",
        "level",
    )
    assert _create(layla, topic=partial["slug"], title="topic only")["level"] is None


def test_the_start_must_be_in_the_future(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    _refused(
        layla.post(SESSIONS, json=_body(date="2026-10-20", time="16:59")), "starts_in_past", "date"
    )
    created = _create(layla, date="2026-10-20", time="17:01")
    assert created["starts_at"] == "2026-10-20T14:01:00Z"


def test_extra_fields_and_missing_owner_are_refused(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    assert layla.post(SESSIONS, json=_body(trainer_id=1)).status_code == 422
    db_session.execute(
        update(Path)
        .where(Path.slug == WEB)
        .values(owner_id=None, backup_owner_id=None, status="coming_soon")
    )
    db_session.flush()
    _refused(sign_in("muna").post(SESSIONS, json=_body()), "path_has_no_owner")


# --- list -------------------------------------------------------------------------------


def test_the_list_puts_open_sessions_first_and_counts_registrations(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    db_session.execute(delete(LiveRegistration))
    first = db_session.scalars(select(LiveSession).where(LiveSession.slug == "js-qa")).one()
    for account_id in db_session.scalars(select(Account.id).limit(2)):
        db_session.add(
            LiveRegistration(session_id=first.id, account_id=account_id, created_at=first.starts_at)
        )
    db_session.flush()
    page = layla.get(f"{SESSIONS}?limit=50").json()
    slugs = [s["slug"] for s in page["items"]]
    ended = [s for s in page["items"] if s["status"] == "ended"]
    open_ = [s for s in page["items"] if s["status"] != "ended"]
    assert slugs == [s["slug"] for s in open_ + ended]
    starts = [s["starts_at"] for s in open_]
    assert starts == sorted(starts)
    assert [s["starts_at"] for s in ended] == sorted((s["starts_at"] for s in ended), reverse=True)
    by_slug = {s["slug"]: s for s in page["items"]}
    assert by_slug["js-qa"]["registrations"] == 2
    recorded = next(s for s in ended if s["has_recording"])
    assert recorded["recording_url"].startswith("https://")
    assert page["total"] == len(slugs)


def test_the_list_is_paginated_and_costs_the_same_for_few_and_many(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    few = _statements(db_session, lambda: layla.get(SESSIONS))
    for index in range(5):
        _create(layla, title=f"extra {index}")
    assert _statements(db_session, lambda: layla.get(SESSIONS)) == few
    assert len(layla.get(f"{SESSIONS}?limit=2&offset=1").json()["items"]) == 2
    for query in ("limit=0", "limit=51", "offset=-1", "offset=10001"):
        assert layla.get(f"{SESSIONS}?{query}").status_code == 422


# --- edit and cancel --------------------------------------------------------------------


def test_edit_changes_only_the_fields_sent(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = layla.get(SESSIONS).json()["items"]
    original = next(s for s in before if s["slug"] == "js-qa")
    response = layla.patch(f"{SESSIONS}/js-qa", json={"time": "21:15", "duration_minutes": 90})
    assert response.status_code == 200, response.text
    changed = response.json()
    assert (changed["date"], changed["time"], changed["duration_minutes"]) == (
        "2026-10-22",
        "21:15",
        90,
    )
    assert changed["title"] == original["title"]
    assert changed["slug"] == "js-qa"
    stored = db_session.scalars(select(LiveSession).where(LiveSession.slug == "js-qa")).one()
    assert stored.description_en is not None
    assert layla.patch(f"{SESSIONS}/js-qa", json={"topic": None}).json()["topic"] is None
    assert layla.patch(f"{SESSIONS}/js-qa", json={"title": "New title"}).json()["title"] == {
        "ar": "New title",
        "en": "New title",
    }
    for bad in ({}, {"title": None}, {"date": "2026-10-19"}, {"platform": "teams"}):
        assert layla.patch(f"{SESSIONS}/js-qa", json=bad).status_code == 422, bad


def test_an_ended_session_cannot_be_edited_or_cancelled(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    _refused(layla.patch(f"{SESSIONS}/html-css-intro", json={"title": "x"}), "session_ended")
    _refused(layla.delete(f"{SESSIONS}/html-css-intro"), "session_ended")


def test_cancel_removes_the_session_and_its_registrations(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    created = _create(layla)
    session_id = db_session.scalar(
        select(LiveSession.id).where(LiveSession.slug == created["slug"])
    )
    assert layla.delete(f"{SESSIONS}/{created['slug']}").status_code == 204
    assert (
        db_session.scalar(
            select(func.count(LiveRegistration.id)).where(LiveRegistration.session_id == session_id)
        )
        == 0
    )
    public = sign_in(None).get("/api/live/sessions?limit=50").json()["items"]
    assert created["slug"] not in [c["slug"] for c in public]
    assert layla.delete(f"{SESSIONS}/{created['slug']}").status_code == 404
