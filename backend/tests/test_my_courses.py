"""The student's course list `GET /api/me/courses` (spec item `student-panel`, feature 1).

Fixtures and helpers come from the course tracking tests (sign-in counters, signed-in browsers).
"""

from collections.abc import Iterator
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.courses.models import Course, CourseEnrollment
from app.my_courses.seed import seed
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_course_tracking import (
    NOT_SIGNED_IN,
    _delete_auth_buckets,
    _finish,
    _signed_in,
    _undo,
)
from tests.test_courses import _count_statements, _insert_course

URL = "/api/me/courses"


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


@pytest.fixture
def student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as the demo student."""
    return _signed_in(app_factory, "nour@masar.example")


@pytest.fixture
def other_student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a second account."""
    return _signed_in(app_factory, "layla@masar.example")


ITEM_FIELDS = {
    "slug",
    "title",
    "cover_kind",
    "trainer",
    "lesson_count",
    "finished_count",
    "percent",
    "next_lesson",
    "tracked_at",
    "completed_at",
}


def _slugs(client: TestClient, query: str = "") -> list[str]:
    response = client.get(f"{URL}{query}")
    assert response.status_code == 200
    return [item["slug"] for item in response.json()["items"]]


def test_signed_out_is_refused(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    response = visitor.get(URL)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_the_seeded_student_sees_both_tabs_with_counts(student: TestClient) -> None:
    progress = student.get(URL).json()
    assert [i["slug"] for i in progress["items"]] == ["git-and-github", "sql-for-data-analysis"]
    assert progress["counts"] == {"in_progress": 2, "completed": 1}
    assert progress["total"] == 2
    completed = student.get(f"{URL}?status=completed").json()
    assert [i["slug"] for i in completed["items"]] == ["javascript-from-scratch"]
    assert completed["counts"] == {"in_progress": 2, "completed": 1}


def test_an_item_carries_the_progress_fields_and_no_others(student: TestClient) -> None:
    git, sql = student.get(URL).json()["items"]
    assert set(git) == ITEM_FIELDS
    assert (git["finished_count"], git["lesson_count"], git["percent"]) == (3, 6, 50)
    assert git["next_lesson"] == {
        "position": 4,
        "title": {"ar": "العمل مع GitHub", "en": "Working with GitHub"},
        "minutes": 25,
    }
    assert git["trainer"]["slug"] == "yousef-ali"
    assert (git["cover_kind"], git["completed_at"]) == ("git", None)
    assert (sql["finished_count"], sql["percent"]) == (2, 2 * 100 // sql["lesson_count"])


def test_a_completed_course_is_one_hundred_percent_without_a_next_lesson(
    student: TestClient,
) -> None:
    item = student.get(f"{URL}?status=completed").json()["items"][0]
    assert (item["percent"], item["next_lesson"]) == (100, None)
    assert item["finished_count"] == item["lesson_count"] == 12
    assert datetime.fromisoformat(item["completed_at"]) == datetime.fromisoformat(
        "2026-10-16T12:00:00+03:00"
    )


def test_an_invalid_status_is_a_validation_error(student: TestClient) -> None:
    response = student.get(f"{URL}?status=all")
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_an_account_sees_only_its_own_courses(
    student: TestClient, other_student: TestClient
) -> None:
    assert other_student.get(URL).json()["counts"] == {"in_progress": 0, "completed": 0}
    assert other_student.put("/api/courses/git-and-github/tracking").status_code == 200
    mine = other_student.get(URL).json()
    assert [(i["slug"], i["finished_count"]) for i in mine["items"]] == [("git-and-github", 0)]
    assert student.get(URL).json()["items"][0]["finished_count"] == 3


def test_in_progress_is_ordered_by_latest_activity_then_slug(student: TestClient) -> None:
    assert _slugs(student) == ["git-and-github", "sql-for-data-analysis"]
    assert _finish(student, 3, "sql-for-data-analysis").status_code == 200
    assert _slugs(student) == ["sql-for-data-analysis", "git-and-github"]
    assert _finish(student, 4, "git-and-github").status_code == 200
    assert _slugs(student) == ["git-and-github", "sql-for-data-analysis"]


def test_completed_is_ordered_by_completion_time_then_slug(
    student: TestClient, db_session: Session
) -> None:
    git = db_session.scalars(
        select(CourseEnrollment).join(Course).where(Course.slug == "git-and-github")
    ).one()
    javascript_at = datetime.fromisoformat("2026-10-16T12:00:00+03:00")
    order = ["git-and-github", "javascript-from-scratch"]
    for completed_at, expected in (
        (datetime.fromisoformat("2026-10-17T12:00:00+03:00"), order),
        (datetime.fromisoformat("2026-10-15T12:00:00+03:00"), order[::-1]),
        (javascript_at, order),
    ):
        git.completed_at = completed_at
        db_session.flush()
        assert _slugs(student, "?status=completed") == expected


def test_finishing_the_last_lesson_moves_the_course_and_undo_moves_it_back(
    student: TestClient,
) -> None:
    for position in (4, 5, 6):
        assert _finish(student, position, "git-and-github").status_code == 200
    assert _slugs(student) == ["sql-for-data-analysis"]
    done = student.get(f"{URL}?status=completed").json()
    assert done["counts"] == {"in_progress": 1, "completed": 2}
    assert "git-and-github" in [i["slug"] for i in done["items"]]
    assert _undo(student, 6, "git-and-github").status_code == 200
    assert "git-and-github" in _slugs(student)
    assert _slugs(student, "?status=completed") == ["javascript-from-scratch"]


def test_an_unpublished_course_is_hidden_and_not_counted(
    student: TestClient, db_session: Session
) -> None:
    db_session.execute(
        Course.__table__.update().where(Course.slug == "git-and-github").values(status="draft")  # type: ignore[attr-defined]
    )
    assert _slugs(student) == ["sql-for-data-analysis"]
    assert student.get(URL).json()["counts"]["in_progress"] == 1


def test_paging_is_validated_and_a_page_keeps_the_full_total(student: TestClient) -> None:
    page = student.get(f"{URL}?limit=1").json()
    assert (len(page["items"]), page["total"], page["limit"], page["offset"]) == (1, 2, 1, 0)
    second = student.get(f"{URL}?limit=1&offset=1").json()
    assert second["items"][0]["slug"] == "sql-for-data-analysis"
    for bad in ("limit=0", "limit=101", "offset=-1", "offset=10001"):
        response = student.get(f"{URL}?{bad}")
        assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_undoing_an_early_lesson_makes_it_the_next_lesson_again(student: TestClient) -> None:
    assert _undo(student, 1, "git-and-github").status_code == 200
    item = student.get(URL).json()["items"][0]
    assert (item["finished_count"], item["next_lesson"]["position"]) == (2, 1)


def test_the_statement_count_does_not_grow_with_the_tracked_courses(
    student: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as few:
        assert len(student.get(f"{URL}?limit=100").json()["items"]) == 2
    for n in range(3):
        course = _insert_course(db_session, "sql", slug=f"extra-{n}")
        assert student.put(f"/api/courses/{course.slug}/tracking").status_code == 200
    with _count_statements(engine) as many:
        assert len(student.get(f"{URL}?limit=100").json()["items"]) == 5
    assert len(many) == len(few)


def test_the_seed_changes_nothing_on_a_second_run(student: TestClient, db_session: Session) -> None:
    before = student.get(f"{URL}?limit=100").json()
    seed(db_session)
    assert student.get(f"{URL}?limit=100").json() == before
