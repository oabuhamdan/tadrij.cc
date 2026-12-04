"""GET /api/admin/overview (spec feature 4 `admin-overview`): statistics, buckets and access."""

from collections.abc import Iterator
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.courses.models import Course, CourseEnrollment, Lesson, LessonCompletion
from tests.conftest import AppFactory, client_for

URL = "/api/admin/overview"
AMMAN = ZoneInfo("Asia/Amman")
PASSWORD_BUCKETS = ("sign-in", "sign-in-email")


def _clear_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(PASSWORD_BUCKETS))
        )


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Sign-in counters commit on their own connection; clear them around each test."""
    _clear_buckets(engine)
    yield None
    _clear_buckets(engine)


def _sign_in(client: TestClient, who: str) -> TestClient:
    response = client.post(
        "/api/auth/sign-in",
        json={"email": f"{who}@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def admin(client: TestClient) -> TestClient:
    return _sign_in(client, "muna")


def _at(day: int, hour: int, minute: int, month: int = 10) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=AMMAN)


def _account_id(db: Session, who: str) -> int:
    return db.scalars(select(Account.id).where(Account.email == f"{who}@tadrij.example")).one()


def test_defaults_and_series_lengths(admin: TestClient) -> None:
    body = admin.get(URL).json()
    assert body["days"] == 30 and body["today"] == "2026-10-20"
    assert len(body["daily"]) == 30 and body["daily"][-1]["date"] == "2026-10-20"
    assert all(len(kpi["series"]) == 30 for kpi in body["kpis"].values())
    for days in (7, 90):
        again = admin.get(f"{URL}?days={days}").json()
        assert len(again["daily"]) == days
        assert all(len(kpi["series"]) == days for kpi in again["kpis"].values())


@pytest.mark.parametrize("days", ["0", "14", "abc"])
def test_other_windows_are_422(admin: TestClient, days: str) -> None:
    assert admin.get(f"{URL}?days={days}").status_code == 422


def test_accounts_card_counts_everyone_and_the_window_joins(admin: TestClient) -> None:
    accounts = admin.get(URL).json()["kpis"]["accounts"]
    assert accounts["value"] == 7
    assert accounts["change"] == 2 and accounts["change_is_percent"] is False
    assert accounts["series"][-1] == 7
    assert accounts["series"] == sorted(accounts["series"])
    assert accounts["series"][0] == 5


def test_activity_is_bucketed_by_amman_day(admin: TestClient, db_session: Session) -> None:
    db_session.execute(delete(LessonCompletion))
    db_session.execute(delete(CourseEnrollment))
    who = _account_id(db_session, "nour")
    lessons = list(db_session.scalars(select(Lesson.id).order_by(Lesson.id).limit(4)))
    course = db_session.scalars(select(Course.id).order_by(Course.id)).first()
    assert course is not None and len(lessons) == 4
    stamps = [_at(19, 23, 59), _at(20, 0, 0), _at(20, 12, 0), _at(20, 0, 0, month=9)]
    for lesson, stamp in zip(lessons, stamps, strict=True):
        db_session.add(LessonCompletion(account_id=who, lesson_id=lesson, finished_at=stamp))
    db_session.add(CourseEnrollment(account_id=who, course_id=course, tracked_at=_at(20, 0, 0)))
    db_session.flush()
    body = admin.get(URL).json()
    finished = body["kpis"]["lessons_finished"]
    assert finished["value"] == 3 and finished["series"][-2:] == [1, 2]
    assert finished["change"] == 200
    assert [d["lessons_finished"] for d in body["daily"][-2:]] == [1, 2]
    tracked = body["kpis"]["courses_tracked"]
    assert tracked["value"] == 1 and tracked["series"][-1] == 1 and tracked["change"] is None


def test_change_is_the_integer_percent_against_the_previous_period(
    admin: TestClient, db_session: Session
) -> None:
    db_session.execute(delete(LessonCompletion))
    who = _account_id(db_session, "nour")
    lessons = list(db_session.scalars(select(Lesson.id).order_by(Lesson.id).limit(4)))
    assert len(lessons) == 4
    stamps = [_at(20, 9, 0), _at(19, 9, 0), _at(18, 9, 0), _at(20, 23, 59, month=9)]
    for lesson, stamp in zip(lessons, stamps, strict=True):
        db_session.add(LessonCompletion(account_id=who, lesson_id=lesson, finished_at=stamp))
    db_session.flush()
    finished = admin.get(URL).json()["kpis"]["lessons_finished"]
    assert finished["value"] == 3 and finished["change"] == 200
    assert finished["change_is_percent"] is True
    db_session.execute(
        update(Account)
        .where(Account.id == _account_id(db_session, "ahmad"))
        .values(created_at=_at(2, 9, 0, month=9))
    )
    db_session.flush()
    joined = admin.get(URL).json()["kpis"]["joined"]
    assert joined["value"] == 1 and joined["change"] == -50


def test_people_match_the_directory_counts(admin: TestClient) -> None:
    people = admin.get(URL).json()["people"]
    counts = admin.get("/api/admin/users").json()["counts"]
    assert people == {"students": 2, "trainers": 4, "owners": 2, "admins": 1}
    assert people == {
        "students": counts["student"],
        "trainers": counts["trainer"],
        "owners": counts["owner"],
        "admins": counts["admin"],
    }


def test_paths_list_in_display_order_with_owner_and_counts(admin: TestClient) -> None:
    paths = admin.get(URL).json()["paths"]
    assert 0 < len(paths) <= 20
    first = paths[0]
    assert set(first) == {
        "slug",
        "title",
        "cover_url",
        "status",
        "owner",
        "topic_count",
        "published_course_count",
    }
    assert first["topic_count"] > 0
    assert all(p["owner"] is None or set(p["owner"]["name"]) == {"ar", "en"} for p in paths)


def test_courses_in_review_counts_only_that_status(admin: TestClient, db_session: Session) -> None:
    assert admin.get(URL).json()["attention"] == {"courses_in_review": 2}
    db_session.execute(
        update(Course)
        .where(Course.id == select(Course.id).limit(1).scalar_subquery())
        .values(status="in_review")
    )
    db_session.flush()
    assert admin.get(URL).json()["attention"] == {"courses_in_review": 3}


def test_no_account_email_or_name_in_the_response(admin: TestClient) -> None:
    text = admin.get(URL).text
    assert "@tadrij.example" not in text
    assert "منى" not in text


def test_query_count_is_fixed(admin: TestClient, db_session: Session) -> None:
    def count_for(query: str) -> int:
        seen: list[str] = []

        def record(*args: object) -> None:
            if str(args[2]).startswith("SELECT"):
                seen.append("select")

        engine = db_session.get_bind()
        event.listen(engine, "before_cursor_execute", record)
        try:
            assert admin.get(f"{URL}{query}").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", record)
        return len(seen)

    few = count_for("?days=7")
    who = _account_id(db_session, "ahmad")
    lessons = list(db_session.scalars(select(Lesson.id).order_by(Lesson.id).limit(3)))
    for lesson in lessons:
        db_session.add(
            LessonCompletion(account_id=who, lesson_id=lesson, finished_at=_at(20, 8, 0))
        )
    db_session.flush()
    assert count_for("?days=90") == few


def test_signed_out_is_401_and_non_admins_are_403(
    app_factory: AppFactory, client: TestClient
) -> None:
    signed_out = client.get(URL)
    assert signed_out.status_code == 401 and signed_out.json()["code"] == "not_signed_in"
    for who in ("nour", "layla"):
        other = _sign_in(client_for(app_factory()), who)
        response = other.get(URL)
        assert response.status_code == 403
        assert response.json()["code"] == "forbidden"
