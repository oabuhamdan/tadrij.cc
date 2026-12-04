"""Tracking a course and finishing lessons (spec item `courses`, feature 3 `course-tracking`).

Sign-in counters commit on their own connection, so the fixture below clears the auth buckets
(prior art `tests/test_auth_roles.py`).
"""

from collections.abc import Iterator
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.courses.models import CourseEnrollment
from tests.conftest import FROZEN_NOW, AppFactory, client_for, with_csrf
from tests.test_courses import _count_statements, _insert_course

SLUG = "git-and-github"
TRACKING = f"/api/courses/{SLUG}/tracking"
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")

pytestmark = pytest.mark.usefixtures("no_seeded_tracking")


def _delete_auth_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
        )


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


def _signed_in(app_factory: AppFactory, email: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as the demo student."""
    return _signed_in(app_factory, "nour@tadrij.example")


@pytest.fixture
def other_student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a second account."""
    return _signed_in(app_factory, "layla@tadrij.example")


def _finish(client: TestClient, position: int, slug: str = SLUG) -> Any:
    return client.put(f"/api/courses/{slug}/lessons/{position}/finished")


def _undo(client: TestClient, position: int, slug: str = SLUG) -> Any:
    return client.delete(f"/api/courses/{slug}/lessons/{position}/finished")


def test_every_route_needs_a_signed_in_account(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    calls = [
        visitor.get(TRACKING),
        visitor.put(TRACKING),
        _finish(visitor, 1),
        _undo(visitor, 1),
    ]
    for response in calls:
        assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_a_student_with_no_tracking_sees_an_empty_state(student: TestClient) -> None:
    response = student.get(TRACKING)
    assert response.status_code == 200
    assert response.json() == {
        "tracking": False,
        "finished_positions": [],
        "finished_count": 0,
        "lesson_count": 6,
        "next_position": None,
        "completed_at": None,
    }


def test_tracking_twice_keeps_the_first_tracked_at(
    student: TestClient, db_session: Session
) -> None:
    first = student.put(TRACKING)
    assert (first.status_code, first.json()["tracking"]) == (200, True)
    assert (first.json()["next_position"], first.json()["lesson_count"]) == (1, 6)
    row = db_session.scalars(select(CourseEnrollment)).one()
    tracked_at = row.tracked_at
    assert tracked_at == datetime.fromisoformat(FROZEN_NOW)
    db_session.expire_all()
    assert student.put(TRACKING).status_code == 200
    assert db_session.scalars(select(CourseEnrollment)).one().tracked_at == tracked_at


def test_finishing_and_undoing_lessons_is_idempotent(student: TestClient) -> None:
    student.put(TRACKING)
    _finish(student, 1)
    body = _finish(student, 2).json()
    assert (body["finished_positions"], body["finished_count"], body["next_position"]) == (
        [1, 2],
        2,
        3,
    )
    assert _finish(student, 2).json() == body
    body = _undo(student, 1).json()
    assert (body["finished_positions"], body["next_position"]) == ([2], 1)
    assert _undo(student, 1).json() == body
    assert student.get(TRACKING).json() == body


def test_the_last_lesson_completes_the_course_and_undo_reopens_it(student: TestClient) -> None:
    student.put(TRACKING)
    for position in range(1, 6):
        assert _finish(student, position).json()["completed_at"] is None
    done = _finish(student, 6).json()
    assert datetime.fromisoformat(done["completed_at"]) == datetime.fromisoformat(FROZEN_NOW)
    assert done["next_position"] is None
    assert _finish(student, 6).json()["completed_at"] == done["completed_at"]
    reopened = _undo(student, 3).json()
    assert (reopened["completed_at"], reopened["next_position"]) == (None, 3)
    assert _finish(student, 3).json()["completed_at"] == done["completed_at"]


def test_finishing_a_lesson_of_an_untracked_course_is_a_conflict(student: TestClient) -> None:
    for response in (_finish(student, 1), _undo(student, 1)):
        assert (response.status_code, response.json()["code"]) == (409, "not_tracking")


@pytest.mark.parametrize("position", [0, 501])
def test_a_position_outside_its_range_is_a_validation_error(
    student: TestClient, position: int
) -> None:
    student.put(TRACKING)
    for response in (_finish(student, position), _undo(student, position)):
        assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_a_position_past_the_last_lesson_is_not_found(student: TestClient) -> None:
    student.put(TRACKING)
    assert _finish(student, 6).status_code == 200
    for response in (_finish(student, 7), _undo(student, 7)):
        assert (response.status_code, response.json()["code"]) == (404, "lesson_not_found")


@pytest.mark.parametrize("status", ["draft", "in_review"])
def test_an_unpublished_course_is_not_found_on_every_route(
    student: TestClient, db_session: Session, status: str
) -> None:
    _insert_course(db_session, status=status)
    base = "/api/courses/test-course"
    responses = [
        student.get(f"{base}/tracking"),
        student.put(f"{base}/tracking"),
        student.put(f"{base}/lessons/1/finished"),
        student.delete(f"{base}/lessons/1/finished"),
    ]
    for response in responses:
        assert (response.status_code, response.json()["code"]) == (404, "course_not_found")


def test_another_account_sees_and_changes_nothing_of_mine(
    student: TestClient, other_student: TestClient
) -> None:
    student.put(TRACKING)
    _finish(student, 1)
    theirs = other_student.get(TRACKING).json()
    assert (theirs["tracking"], theirs["finished_positions"]) == (False, [])
    assert _finish(other_student, 1).status_code == 409
    assert student.get(TRACKING).json()["finished_positions"] == [1]
    other_student.put(TRACKING)
    _undo(other_student, 1)
    assert student.get(TRACKING).json()["finished_positions"] == [1]
    assert other_student.get(TRACKING).json()["finished_positions"] == []


def test_state_changes_without_a_csrf_token_are_refused(student: TestClient) -> None:
    del student.headers["X-CSRF-Token"]
    responses = [
        student.put(TRACKING),
        student.put(f"/api/courses/{SLUG}/lessons/1/finished"),
        student.delete(f"/api/courses/{SLUG}/lessons/1/finished"),
    ]
    for response in responses:
        assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_the_progress_response_carries_only_the_listed_fields(student: TestClient) -> None:
    assert set(student.put(TRACKING).json()) == {
        "tracking",
        "finished_positions",
        "finished_count",
        "lesson_count",
        "next_position",
        "completed_at",
    }


def test_the_statement_count_does_not_grow_with_the_lessons(
    student: TestClient, engine: Engine
) -> None:
    long_slug = "react-for-beginners"
    student.put(TRACKING)
    student.put(f"/api/courses/{long_slug}/tracking")
    for position in (1, 2, 3):
        _finish(student, position, long_slug)
        _finish(student, position)
    with _count_statements(engine) as short:
        _finish(student, 4)
    with _count_statements(engine) as long:
        _finish(student, 4, long_slug)
    assert len(long) == len(short)
