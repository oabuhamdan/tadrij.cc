"""GET /api/courses and /api/courses/paths (spec item `courses`, feature 1 `course-catalogue`)."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.discovery import discover_seeds
from app.courses.models import Course, CourseTopic, Lesson
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

SEEDED = [
    "javascript-from-scratch",
    "git-and-github",
    "react-for-beginners",
    "nodejs-and-apis",
    "sql-for-data-analysis",
    "python-for-data",
]


def _insert_course(session: Session, topic_slug: str | None = None, **overrides: Any) -> Course:
    """A valid published course with one lesson (and a link to a web topic), flushed."""
    trainer_id = session.scalars(select(Trainer.id).where(Trainer.slug == "layla-haddad")).one()
    values: dict[str, Any] = {
        "slug": "test-course",
        "title_ar": "ت",
        "title_en": "T",
        "summary_ar": "ملخص",
        "summary_en": "Summary",
        "about_ar": "عن",
        "about_en": "About",
        "trainer_id": trainer_id,
        "cover_url": None,
        "status": "published",
        "display_order": 99,
        "created_at": clock.now(),
        "updated_at": clock.now(),
    }
    values.update(overrides)
    course = Course(**values)
    session.add(course)
    session.flush()
    session.add(
        Lesson(course_id=course.id, position=1, title_ar="د", title_en="L", duration_seconds=90)
    )
    if topic_slug is not None:
        topic_id = session.scalars(select(Topic.id).where(Topic.slug == topic_slug)).one()
        session.add(CourseTopic(course_id=course.id, topic_id=topic_id, level="essentials"))
    session.flush()
    return course


def _slugs(client: TestClient, query: str = "") -> list[str]:
    return [item["slug"] for item in client.get(f"/api/courses{query}").json()["items"]]


def test_the_catalogue_lists_six_cards_in_the_designs_order(client: TestClient) -> None:
    body = client.get("/api/courses").json()
    items = body["items"]
    assert body["total"] == 6
    assert [item["slug"] for item in items] == SEEDED
    assert [item["lesson_count"] for item in items] == [12, 6, 14, 11, 10, 9]
    assert [item["duration_minutes"] for item in items] == [284, 150, 540, 420, 300, 360]
    assert [item["path"]["slug"] for item in items] == ["web-development"] * 4 + [
        "data-analysis"
    ] * 2
    first = items[0]
    assert first["title"]["en"] == "JavaScript from Scratch"
    assert first["trainer"]["name"]["en"] == "Layla Haddad"
    assert first["cover_url"] == "https://picsum.photos/seed/javascript-from-scratch/640/360"
    assert set(first) == {
        "slug", "title", "summary", "cover_url", "lesson_count", "duration_minutes",
        "trainer", "path",
    }  # fmt: skip


def test_a_path_filters_the_catalogue(client: TestClient) -> None:
    assert _slugs(client, "?path=data-analysis") == ["sql-for-data-analysis", "python-for-data"]
    assert _slugs(client, "?path=web-development") == SEEDED[:4]
    body = client.get("/api/courses?path=no-such-path").json()
    assert (body["items"], body["total"]) == ([], 0)


@pytest.mark.parametrize(
    "query", ["path=Bad Slug", "path=", "path=" + "a" * 65, "limit=0", "limit=101"]
)
def test_a_bad_query_is_a_validation_error(client: TestClient, query: str) -> None:
    response = client.get(f"/api/courses?{query}")
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_the_limit_bounds_are_accepted(client: TestClient) -> None:
    assert len(client.get("/api/courses?limit=100").json()["items"]) == 6
    body = client.get("/api/courses?limit=1&offset=1").json()
    assert ([item["slug"] for item in body["items"]], body["total"]) == (SEEDED[1:2], 6)


@pytest.mark.parametrize("status", ["draft", "in_review"])
def test_an_unpublished_course_is_hidden_everywhere(
    client: TestClient, db_session: Session, status: str
) -> None:
    _insert_course(db_session, "sql", status=status, display_order=0)
    assert "test-course" not in _slugs(client)
    assert "test-course" not in _slugs(client, "?path=data-analysis")
    paths = {p["slug"]: p["course_count"] for p in client.get("/api/courses/paths").json()}
    assert paths == {"web-development": 4, "data-analysis": 2}


def test_the_paths_filter_lists_live_paths_with_published_courses(
    client: TestClient, db_session: Session
) -> None:
    body = client.get("/api/courses/paths").json()
    assert [(p["slug"], p["course_count"]) for p in body] == [
        ("web-development", 4),
        ("data-analysis", 2),
    ]
    assert body[0]["title"]["en"] == "Web Development"
    db_session.execute(
        Path.__table__.update().where(Path.slug == "data-analysis").values(status="draft")  # type: ignore[attr-defined]
    )
    assert [p["slug"] for p in client.get("/api/courses/paths").json()] == ["web-development"]


def test_a_course_without_a_topic_has_no_path(client: TestClient, db_session: Session) -> None:
    _insert_course(db_session)
    item = client.get("/api/courses?limit=100").json()["items"][-1]
    assert (item["slug"], item["path"], item["duration_minutes"]) == ("test-course", None, 2)


def test_a_photo_key_becomes_a_media_url(client: TestClient, db_session: Session) -> None:
    layla = db_session.scalars(select(Trainer).where(Trainer.slug == "layla-haddad")).one()
    layla.photo = "trainers/layla.webp"
    db_session.flush()
    trainer = client.get("/api/courses").json()["items"][0]["trainer"]
    assert trainer["photo_url"] == "https://picsum.photos/trainers/layla.webp"


def test_an_invalid_stored_photo_is_null_and_logged_by_slug_only(
    client: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    layla = db_session.scalars(select(Trainer).where(Trainer.slug == "layla-haddad")).one()
    layla.photo = "http://evil.example/x.png"
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        trainer = client.get("/api/courses").json()["items"][0]["trainer"]
    assert trainer["photo_url"] is None
    assert "trainer layla-haddad" in caplog.text
    assert "evil.example" not in caplog.text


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


def test_the_statement_count_does_not_grow_with_the_courses(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as six:
        assert len(client.get("/api/courses?limit=100").json()["items"]) == 6
    for n in range(3):
        _insert_course(db_session, "sql", slug=f"extra-{n}")
    with _count_statements(engine) as nine:
        assert len(client.get("/api/courses?limit=100").json()["items"]) == 9
    assert len(nine) == len(six)


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    def counts() -> tuple[int, ...]:
        return tuple(
            db_session.scalar(select(func.count()).select_from(model)) or 0
            for model in (Course, Lesson, CourseTopic, Trainer)
        )

    before = counts()
    for step in discover_seeds():
        step.run(db_session)
    db_session.flush()
    assert counts() == before
    # six published sample courses plus the two waiting ones of `admin_courses` (8 + 5 lessons)
    assert before[:3] == (8, 12 + 6 + 14 + 11 + 10 + 9 + 8 + 5, 12 + 2 * 3)


def test_the_openapi_schema_forbids_extra_fields_and_has_no_ids(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert schemas["CourseCard"]["additionalProperties"] is False
    assert "id" not in schemas["CourseCard"]["properties"]


# --- GET /api/courses/{slug} (feature 2 `course-lessons`) ---


def test_the_course_page_has_lessons_parts_and_the_owned_path(client: TestClient) -> None:
    response = client.get("/api/courses/javascript-from-scratch")
    assert response.status_code == 200
    body = response.json()
    assert body["about"]["en"]
    lessons = body["lessons"]
    assert [lesson["position"] for lesson in lessons] == list(range(1, 13))
    assert [lessons[0]["duration_seconds"], lessons[1]["duration_seconds"]] == [500, 1450]
    assert lessons[0]["video_url"] == "https://www.youtube-nocookie.com/embed/M7lc1UVf-VE"
    assert body["trainer"]["owns_path"]["slug"] == "web-development"
    assert [(p["path"]["slug"], p["topic"]["slug"], p["levels"]) for p in body["parts"]] == [
        ("web-development", "javascript", ["essentials", "mastery"])
    ]
    assert body["path"]["slug"] == "web-development"
    assert (body["lesson_count"], body["duration_minutes"]) == (12, 284)
    assert "id" not in body and "id" not in lessons[0] and "id" not in body["trainer"]


def test_a_trainer_who_owns_no_path_has_no_owns_path(client: TestClient) -> None:
    body = client.get("/api/courses/git-and-github").json()
    assert body["trainer"]["owns_path"] is None


@pytest.mark.parametrize("status", ["draft", "in_review"])
def test_unknown_or_unpublished_courses_are_404(
    client: TestClient, db_session: Session, status: str
) -> None:
    _insert_course(db_session, status=status)
    for slug in ("test-course", "no-such-course"):
        response = client.get(f"/api/courses/{slug}")
        assert response.status_code == 404
        assert response.json()["code"] == "course_not_found"


@pytest.mark.parametrize("slug", ["Bad_Slug", "a" * 65])
def test_a_malformed_slug_is_a_validation_error(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/courses/{slug}")
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


@pytest.mark.parametrize("url", ["http://example.com/x", "https://evil.example/embed/x", None])
def test_a_video_link_that_may_not_be_embedded_is_null(
    client: TestClient, db_session: Session, url: str | None
) -> None:
    query = select(Lesson).join(Course).where(Course.slug == "git-and-github")
    lesson = db_session.scalars(query).first()
    assert lesson is not None
    lesson.video_url = url
    db_session.flush()
    lessons = client.get("/api/courses/git-and-github").json()["lessons"]
    assert len(lessons) == 6
    assert [item["video_url"] is None for item in lessons].count(True) == 1


def test_a_course_without_a_topic_has_no_parts(client: TestClient, db_session: Session) -> None:
    _insert_course(db_session)
    body = client.get("/api/courses/test-course").json()
    assert (body["parts"], body["path"]) == ([], None)


def test_the_course_page_statement_count_is_fixed(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    _insert_course(db_session, "sql", slug="one-lesson")
    with _count_statements(engine) as one:
        assert len(client.get("/api/courses/one-lesson").json()["lessons"]) == 1
    with _count_statements(engine) as twelve:
        assert len(client.get("/api/courses/javascript-from-scratch").json()["lessons"]) == 12
    assert len(twelve) == len(one)
