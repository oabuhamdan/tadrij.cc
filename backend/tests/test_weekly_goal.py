"""The weekly goal `PUT /api/me/weekly-goal` and `Dashboard.weekly` (feature `weekly-goal`).

The frozen clock is Tuesday 20 Oct 2026 17:00 Amman, so the week is Saturday 17 Oct to
Saturday 24 Oct 00:00 (+03:00). Every test signs up a fresh student.
"""

from collections.abc import Iterator
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.courses.models import Lesson, LessonCompletion
from app.my_roadmap.models import LevelCompletion
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_course_tracking import NOT_SIGNED_IN
from tests.test_courses import _count_statements
from tests.test_my_roadmap import _complete, _delete_auth_buckets, _level, _new_student

GOAL = "/api/me/weekly-goal"
DASHBOARD = "/api/me/dashboard"
WEEK_END = "2026-10-24T00:00:00+03:00"


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-up attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


@pytest.fixture
def student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a brand-new student."""
    return _new_student(app_factory)


def _weekly(client: TestClient) -> dict[str, Any]:
    body: dict[str, Any] = client.get(DASHBOARD).json()["weekly"]
    return body


def _account_id(db: Session) -> int:
    """The newest account: the student the test just signed up."""
    return db.scalars(select(Account.id).order_by(Account.id.desc())).first() or 0


def _level_hours(db: Session, slug: str, depth: int = 1) -> int:
    return db.scalars(
        select(TopicLevel.hours)
        .join(Topic, Topic.id == TopicLevel.topic_id)
        .where(Topic.slug == slug, TopicLevel.depth == depth)
    ).one()


def _move_completion(db: Session, when: str) -> None:
    db.execute(update(LevelCompletion).values(completed_at=datetime.fromisoformat(when)))
    db.flush()


def test_a_student_who_never_saved_gets_six_hours(student: TestClient) -> None:
    assert _weekly(student) == {
        "goal_hours": 6,
        "saved": False,
        "learned_minutes": 0,
        "ends_at": _weekly(student)["ends_at"],
    }


def test_the_week_ends_next_saturday_midnight_in_amman(student: TestClient) -> None:
    ends = datetime.fromisoformat(_weekly(student)["ends_at"])
    assert ends == datetime.fromisoformat(WEEK_END)


def test_put_saves_and_a_second_put_changes_the_goal(student: TestClient) -> None:
    first = student.put(GOAL, json={"hours": 4})
    assert (first.status_code, first.json()["goal_hours"], first.json()["saved"]) == (200, 4, True)
    assert _weekly(student)["goal_hours"] == 4
    assert student.put(GOAL, json={"hours": 2}).json()["goal_hours"] == 2
    assert _weekly(student) == {**_weekly(student), "goal_hours": 2, "saved": True}


def test_put_refuses_bad_bodies_with_the_hours_field(student: TestClient) -> None:
    for body in ({"hours": 3}, {"hours": 0}, {"hours": "four"}, {}):
        response = student.put(GOAL, json=body)
        assert (response.status_code, response.json()["code"]) == (422, "validation_error")
        assert "hours" in response.json()["fields"], body
    extra = student.put(GOAL, json={"hours": 4, "account_id": 1})
    assert (extra.status_code, extra.json()["code"]) == (422, "validation_error")
    assert _weekly(student)["saved"] is False


def test_put_needs_csrf_and_a_session(app_factory: AppFactory, student: TestClient) -> None:
    bare = client_for(app_factory())
    bare.cookies.update(student.cookies)
    response = bare.put(GOAL, json={"hours": 4})
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")
    visitor = with_csrf(client_for(app_factory()))
    response = visitor.put(GOAL, json={"hours": 4})
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_one_students_goal_does_not_reach_another(
    app_factory: AppFactory, student: TestClient
) -> None:
    student.put(GOAL, json={"hours": 2})
    other = _new_student(app_factory)
    assert _weekly(other) == {**_weekly(other), "goal_hours": 6, "saved": False}


def test_a_completed_level_adds_its_hours_and_undo_removes_them(
    student: TestClient, db_session: Session
) -> None:
    hours = _level_hours(db_session, "html")
    _complete(student, "html")
    assert _weekly(student)["learned_minutes"] == hours * 60
    assert student.delete(_level("html", "essentials")).status_code == 200
    assert _weekly(student)["learned_minutes"] == 0


def test_the_week_runs_from_saturday_midnight_to_friday_midnight(
    student: TestClient, db_session: Session
) -> None:
    hours = _level_hours(db_session, "html")
    _complete(student, "html")
    counted = {
        "2026-10-23T23:59:00+03:00": True,  # Friday last minute
        "2026-10-24T00:00:00+03:00": False,  # next Saturday starts the next week
        "2026-10-17T00:00:00+03:00": True,  # this Saturday starts this week
        "2026-10-16T23:59:00+03:00": False,  # the Friday before
    }
    for when, inside in counted.items():
        _move_completion(db_session, when)
        expected = hours * 60 if inside else 0
        assert _weekly(student)["learned_minutes"] == expected, when


def test_finished_lessons_add_their_duration_and_other_accounts_add_nothing(
    student: TestClient, db_session: Session
) -> None:
    lesson = db_session.scalars(select(Lesson).limit(1)).one()
    me = _account_id(db_session)
    db_session.add(
        LessonCompletion(
            account_id=me, lesson_id=lesson.id, finished_at=datetime.fromisoformat(WEEK_END)
        )
    )
    db_session.flush()
    assert _weekly(student)["learned_minutes"] == 0  # finished the moment the week ended
    db_session.execute(
        update(LessonCompletion).values(finished_at=datetime.fromisoformat("2026-10-19T10:00:00Z"))
    )
    db_session.flush()
    assert _weekly(student)["learned_minutes"] == lesson.duration_seconds // 60


def test_the_statement_count_does_not_grow_with_progress(
    student: TestClient, engine: Engine
) -> None:
    with _count_statements(engine) as fresh:
        student.get(DASHBOARD)
    _complete(student, "html")
    with _count_statements(engine) as later:
        student.get(DASHBOARD)
    assert len(later) == len(fresh)
