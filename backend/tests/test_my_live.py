"""The student's live sessions `/api/me/live/*` and `/api/me/badges` (student-panel, feature 2)."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core import clock
from app.live.models import LiveRegistration, LiveSession
from app.my_live import service
from app.my_live.seed import seed
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_course_tracking import NOT_SIGNED_IN, _delete_auth_buckets, _signed_in
from tests.test_courses import _count_statements
from tests.test_live_session import _starts_in

REGISTRATIONS = "/api/me/live/registrations"
RECORDINGS = "/api/me/live/recordings"
BADGES = "/api/me/badges"
GITHUB_JOIN = "https://zoom.us/j/1000000003"
ITEM_FIELDS = {
    "slug",
    "title",
    "starts_at",
    "ends_at",
    "duration_minutes",
    "platform",
    "status",
    "join_opens_at",
    "join_url",
    "has_recording",
    "trainer",
    "path",
}


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


@pytest.fixture
def student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as the demo student."""
    return _signed_in(app_factory, "nour@tadrij.example")


@pytest.fixture
def other_student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a second account."""
    return _signed_in(app_factory, "layla@tadrij.example")


def _slugs(client: TestClient, url: str = REGISTRATIONS) -> list[str]:
    response = client.get(url)
    assert response.status_code == 200
    return [item["slug"] for item in response.json()["items"]]


@pytest.mark.parametrize("url", [REGISTRATIONS, RECORDINGS, BADGES])
def test_signed_out_is_refused(app_factory: AppFactory, url: str) -> None:
    visitor = with_csrf(client_for(app_factory()))
    response = visitor.get(url)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_the_seeded_student_sees_two_upcoming_sessions(student: TestClient) -> None:
    body = student.get(REGISTRATIONS).json()
    assert [i["slug"] for i in body["items"]] == ["first-github-repo", "js-qa"]
    assert body["total"] == 2
    github = body["items"][0]
    assert set(github) == ITEM_FIELDS
    assert github["status"] == "upcoming"
    assert github["trainer"]["slug"] == "yousef-ali"
    assert github["path"]["slug"] == "web-development"
    assert github["has_recording"] is False


def test_an_account_sees_only_its_own_registrations(
    student: TestClient, other_student: TestClient
) -> None:
    assert _slugs(other_student) == []
    assert other_student.put("/api/live/sessions/sql-joins/registration").status_code == 201
    assert _slugs(other_student) == ["sql-joins"]
    assert "sql-joins" not in _slugs(student)


JOIN_WINDOW = [
    (timedelta(minutes=10, seconds=1), False, "upcoming"),
    (timedelta(minutes=10), True, "starting_soon"),
    (timedelta(0), True, "live"),
    (timedelta(minutes=-44, seconds=-59), True, "live"),
    (timedelta(minutes=-45), False, "ended"),
]


@pytest.mark.parametrize(("offset", "open_now", "status"), JOIN_WINDOW)
def test_the_join_link_follows_the_ten_minute_window(
    student: TestClient, db_session: Session, offset: timedelta, open_now: bool, status: str
) -> None:
    _starts_in(db_session, offset, "first-github-repo")
    items = {i["slug"]: i for i in student.get(REGISTRATIONS).json()["items"]}
    if status == "ended":
        assert "first-github-repo" not in items
        return
    item = items["first-github-repo"]
    assert item["join_url"] == (GITHUB_JOIN if open_now else None)
    assert item["status"] == status
    opens_at = datetime.fromisoformat(item["join_opens_at"])
    assert opens_at == clock.now() + offset - timedelta(minutes=10)


def test_the_join_link_never_reaches_an_unregistered_account(
    other_student: TestClient, db_session: Session
) -> None:
    _starts_in(db_session, timedelta(0), "first-github-repo")
    assert GITHUB_JOIN not in other_student.get(REGISTRATIONS).text
    assert GITHUB_JOIN not in other_student.get(RECORDINGS).text


def test_recordings_are_ended_registered_sessions_with_a_recording(
    student: TestClient, db_session: Session
) -> None:
    body = student.get(RECORDINGS).json()
    assert [i["slug"] for i in body["items"]] == ["excel-pivot-tables"]
    assert body["items"][0]["join_url"] is None
    assert body["items"][0]["status"] == "ended"
    assert "youtube" not in student.get(RECORDINGS).text
    # An ended session without a recording is absent; one with a recording shows newest first.
    _starts_in(db_session, timedelta(minutes=-45), "first-github-repo")
    assert _slugs(student, RECORDINGS) == ["excel-pivot-tables"]
    recorded = db_session.scalars(
        select(LiveSession).where(LiveSession.slug == "first-github-repo")
    ).one()
    recorded.recording_url = "https://www.youtube-nocookie.com/embed/sample-github"
    db_session.flush()
    assert _slugs(student, RECORDINGS) == ["first-github-repo", "excel-pivot-tables"]


def test_the_badge_counts_sessions_starting_within_a_day(
    student: TestClient, db_session: Session
) -> None:
    assert student.get(BADGES).json() == {"live": 1}
    assert student.put("/api/live/sessions/sql-joins/registration").status_code == 201
    assert student.get(BADGES).json() == {"live": 1}  # sql-joins is days away
    _starts_in(db_session, timedelta(hours=24), "sql-joins")
    assert student.get(BADGES).json() == {"live": 2}
    _starts_in(db_session, timedelta(hours=24, seconds=1), "sql-joins")
    assert student.get(BADGES).json() == {"live": 1}
    _starts_in(db_session, timedelta(minutes=-45), "first-github-repo")  # ended
    assert student.get(BADGES).json() == {"live": 0}


def test_next_registered_session(db_session: Session, student: TestClient) -> None:
    account_id = db_session.scalars(
        select(LiveRegistration.account_id).join(LiveSession).where(LiveSession.slug == "js-qa")
    ).one()
    soonest = service.next_registered_session(db_session, account_id)
    assert soonest is not None and soonest.slug == "first-github-repo"
    db_session.execute(delete(LiveRegistration))
    assert service.next_registered_session(db_session, account_id) is None


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "offset=10001", "limit=x"])
@pytest.mark.parametrize("url", [REGISTRATIONS, RECORDINGS])
def test_page_bounds_are_validated(student: TestClient, url: str, query: str) -> None:
    response = student.get(f"{url}?{query}")
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_pagination_windows_the_list(student: TestClient) -> None:
    body = student.get(f"{REGISTRATIONS}?limit=1&offset=1").json()
    assert [i["slug"] for i in body["items"]] == ["js-qa"]
    assert (body["total"], body["limit"], body["offset"]) == (2, 1, 1)


def test_the_statement_count_does_not_grow_with_the_sessions(
    student: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as two:
        assert len(student.get(REGISTRATIONS).json()["items"]) == 2
    for slug in ("sql-joins", "react-project-review", "python-data-qa"):
        assert student.put(f"/api/live/sessions/{slug}/registration").status_code == 201
    with _count_statements(engine) as five:
        assert len(student.get(REGISTRATIONS).json()["items"]) == 5
    assert len(five) == len(two)


def test_seeding_twice_changes_nothing(db_session: Session, student: TestClient) -> None:
    before = _slugs(student)
    seed(db_session)
    seed(db_session)
    db_session.flush()
    assert _slugs(student) == before
