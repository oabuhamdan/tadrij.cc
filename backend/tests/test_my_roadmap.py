"""Level progress, unlocking and fork choice (spec item `my-roadmap`, feature `level-progress`).

Each test signs up a fresh student, so progress never leaks between tests; the seeded demo
student is used only to check the seed.
"""

import itertools
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.my_roadmap import seed as my_roadmap_seed
from app.my_roadmap.models import LevelCompletion
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_courses import _count_statements
from tests.test_roadmaps import _insert_path

BASE = "/api/me/paths/web-development"
PROGRESS = f"{BASE}/progress"
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}
PATH_NOT_FOUND = {
    "code": "path_not_found",
    "message": "This path is not open yet or does not exist.",
    "fields": {},
}
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")
_emails = itertools.count(1)


def _delete_auth_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
        )


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-up or sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


def _new_student(app_factory: AppFactory) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {
        "display_name": "Student",
        "email": f"progress-{next(_emails)}@example.test",
        "password": "correct horse battery",
    }
    assert browser.post("/api/auth/sign-up", json=body).status_code == 201
    return browser


@pytest.fixture
def student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a brand-new student."""
    return _new_student(app_factory)


def _level(topic: str, depth: str) -> str:
    return f"{BASE}/topics/{topic}/levels/{depth}"


def _complete(student: TestClient, topic: str, depth: str = "essentials") -> dict[str, Any]:
    response = student.put(_level(topic, depth))
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _states(body: dict[str, Any]) -> dict[str, str]:
    return {node["slug"]: node["state"] for node in body["nodes"]}


def _error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["code"]


def _to_fork(student: TestClient) -> None:
    for topic in ("html", "javascript", "git"):
        _complete(student, topic)


def test_a_fresh_student_sees_the_first_topic_and_nothing_else(student: TestClient) -> None:
    body = student.get(PROGRESS).json()
    assert (body["target"], body["effective_target"], body["percent"]) == (None, "essentials", 0)
    assert body["next"] == {"slug": "html", "depth": "essentials"}
    states = _states(body)
    assert states["html"] == "available"
    assert {s for slug, s in states.items() if slug != "html"} == {"locked"}
    assert states["fork"] == "locked"
    assert body["forks"] == [{"fork": "fork", "chosen": None, "branches": ["react", "node"]}]


def test_completing_a_level_fills_the_node_and_unlocks_the_next(student: TestClient) -> None:
    body = _complete(student, "html")
    node = next(n for n in body["nodes"] if n["slug"] == "html")
    assert (node["state"], node["completed_depths"]) == ("done", ["essentials"])
    assert _states(body)["javascript"] == "available"
    assert body["next"] == {"slug": "javascript", "depth": "essentials"}


def test_repeating_a_completion_keeps_the_first_completed_at(
    student: TestClient, db_session: Session
) -> None:
    _complete(student, "html")
    first = db_session.scalars(select(LevelCompletion.completed_at)).all()
    again = _complete(student, "html")
    assert db_session.scalars(select(LevelCompletion.completed_at)).all() == first
    assert again["percent"] > 0


def test_percent_follows_the_target_and_the_written_levels(student: TestClient) -> None:
    _complete(student, "html")
    assert student.get(PROGRESS).json()["percent"] == 17  # 1 of 6 counted topics, 16.67 up
    assert student.put(f"{BASE}/target", json={"depth": "practitioner"}).status_code == 200
    body = student.get(PROGRESS).json()
    # caps: html 2, javascript 2, git 1 (one level), react 2, projects 2, deployment 1
    assert (body["percent"], body["target"]) == (10, "practitioner")
    assert next(n for n in body["nodes"] if n["slug"] == "html")["completed_depths"] == [
        "essentials"
    ]
    assert body["next"] == {"slug": "html", "depth": "practitioner"}


def test_a_half_percent_rounds_up_and_nothing_to_count_is_zero(
    student: TestClient, db_session: Session
) -> None:
    path = _insert_path(db_session, slug="eight-topics")
    for n in range(1, 9):
        topic = Topic(
            path_id=path.id,
            slug=f"t{n}",
            kind="topic",
            title_ar="ت",
            title_en="T",
            short_title_ar="ت",
            short_title_en="T",
            step=n,
            step_position=1,
        )
        db_session.add(topic)
        db_session.flush()
        db_session.add(
            TopicLevel(topic_id=topic.id, depth=1, summary_ar="م", summary_en="S", hours=1)
        )
    empty = _insert_path(db_session, slug="no-levels")
    db_session.flush()
    base = "/api/me/paths/eight-topics"
    assert student.put(f"{base}/topics/t1/levels/essentials").status_code == 200
    assert student.get(f"{base}/progress").json()["percent"] == 13  # 1 of 8 is 12.5, up
    assert student.get(f"/api/me/paths/{empty.slug}/progress").json()["percent"] == 0


def test_a_target_change_never_changes_completed_depths(student: TestClient) -> None:
    _complete(student, "html")
    before = student.get(PROGRESS).json()["nodes"]
    student.put(f"{BASE}/target", json={"depth": "mastery"})
    after = student.get(PROGRESS).json()["nodes"]
    assert [n["completed_depths"] for n in after] == [n["completed_depths"] for n in before]


def test_levels_complete_in_order_and_only_when_written_and_unlocked(student: TestClient) -> None:
    assert _error(student.put(_level("html", "practitioner"))) == (409, "previous_level_missing")
    assert _error(student.put(_level("git", "practitioner"))) == (404, "level_not_found")
    assert _error(student.put(_level("javascript", "essentials"))) == (409, "topic_locked")
    assert _error(student.put(_level("fork", "essentials"))) == (404, "topic_not_found")
    assert _error(student.put(_level("milestone", "essentials"))) == (404, "topic_not_found")
    assert _error(student.put(_level("nope", "essentials"))) == (404, "topic_not_found")
    assert student.put(_level("html", "expert")).status_code == 422


def test_deeper_levels_do_not_change_whether_the_next_topic_is_available(
    student: TestClient,
) -> None:
    _complete(student, "html")
    _complete(student, "html", "practitioner")
    states = _states(student.get(PROGRESS).json())
    assert (states["html"], states["javascript"]) == ("done", "available")


def test_undo_goes_back_and_is_idempotent(student: TestClient) -> None:
    _complete(student, "html")
    response = student.delete(_level("html", "essentials"))
    assert response.status_code == 200
    states = _states(response.json())
    assert (states["html"], states["javascript"]) == ("available", "locked")
    assert student.delete(_level("html", "essentials")).status_code == 200


def test_undo_is_refused_while_later_work_depends_on_the_level(student: TestClient) -> None:
    _complete(student, "html")
    _complete(student, "html", "practitioner")
    assert _error(student.delete(_level("html", "essentials"))) == (409, "later_level_done")
    student.delete(_level("html", "practitioner"))
    _complete(student, "javascript")
    assert _error(student.delete(_level("html", "essentials"))) == (409, "next_topic_started")


def test_the_fork_opens_after_git_and_the_choice_picks_the_branch(student: TestClient) -> None:
    choice = f"{BASE}/forks/fork/choice"
    assert _error(student.put(choice, json={"topic": "react"})) == (409, "fork_locked")
    _to_fork(student)
    assert _states(student.get(PROGRESS).json())["fork"] == "available"
    assert student.get(PROGRESS).json()["next"] == {"slug": "fork", "depth": None}
    body = student.put(choice, json={"topic": "react"}).json()
    states = _states(body)
    assert (states["fork"], states["react"], states["node"]) == ("done", "available", "locked")
    counted = {n["slug"] for n in body["nodes"] if n["counted"]}
    assert "react" in counted and "node" not in counted
    assert body["next"] == {"slug": "react", "depth": "essentials"}
    assert body["forks"][0]["chosen"] == "react"


def test_switching_branch_keeps_completions_and_changes_the_counted_set(
    student: TestClient,
) -> None:
    choice = f"{BASE}/forks/fork/choice"
    _to_fork(student)
    student.put(choice, json={"topic": "react"})
    _complete(student, "react")
    body = student.put(choice, json={"topic": "node"}).json()
    react = next(n for n in body["nodes"] if n["slug"] == "react")
    assert (react["completed_depths"], react["counted"]) == (["essentials"], False)
    assert _states(body)["node"] == "available"


def test_a_bad_choice_is_a_422_and_a_non_fork_is_a_404(student: TestClient) -> None:
    _to_fork(student)
    choice = f"{BASE}/forks/fork/choice"
    for topic in ("html", "unknown"):
        response = student.put(choice, json={"topic": topic})
        assert (response.status_code, response.json()["fields"]) == (
            422,
            {"topic": "invalid_choice"},
        )
    assert student.put(choice, json={}).json()["fields"] == {"topic": "missing"}
    assert _error(student.put(f"{BASE}/forks/html/choice", json={"topic": "react"})) == (
        404,
        "topic_not_found",
    )


def test_next_is_null_when_everything_up_to_the_target_is_done(student: TestClient) -> None:
    _to_fork(student)
    student.put(f"{BASE}/forks/fork/choice", json={"topic": "react"})
    for topic in ("react", "projects", "deployment"):
        body = _complete(student, topic)
    assert (body["percent"], body["next"]) == (100, None)


def test_signed_out_and_csrf_and_path_lookup(app_factory: AppFactory, student: TestClient) -> None:
    visitor = with_csrf(client_for(app_factory()))
    for response in (
        visitor.get(PROGRESS),
        visitor.put(_level("html", "essentials")),
        visitor.delete(_level("html", "essentials")),
        visitor.put(f"{BASE}/forks/fork/choice", json={"topic": "react"}),
    ):
        assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)
    bare = client_for(app_factory())
    bare.cookies.update(student.cookies)
    for response in (
        bare.put(_level("html", "essentials")),
        bare.delete(_level("html", "essentials")),
        bare.put(f"{BASE}/forks/fork/choice", json={"topic": "react"}),
    ):
        assert _error(response) == (403, "csrf_failed")


@pytest.mark.parametrize("slug", ["unknown", "Bad Slug", "a" * 65, "draft-path", "soon-path"])
def test_an_unopened_or_malformed_path_is_one_404(
    student: TestClient, db_session: Session, slug: str
) -> None:
    _insert_path(
        db_session,
        slug="draft-path",
        status="draft",
        audience=None,
        owner_id=None,
        hours_essentials=None,
        hours_practitioner=None,
        hours_mastery=None,
    )
    _insert_path(db_session, slug="soon-path", status="coming_soon")
    url = f"/api/me/paths/{slug}"
    for response in (
        student.get(f"{url}/progress"),
        student.put(f"{url}/topics/html/levels/essentials"),
        student.delete(f"{url}/topics/html/levels/essentials"),
        student.put(f"{url}/forks/fork/choice", json={"topic": "react"}),
    ):
        assert (response.status_code, response.json()) == (404, PATH_NOT_FOUND)


def test_two_students_never_see_each_others_progress(
    app_factory: AppFactory, student: TestClient
) -> None:
    _complete(student, "html")
    other = _new_student(app_factory)
    assert _states(other.get(PROGRESS).json())["html"] == "available"


def test_the_seeded_student_has_three_rings_and_git_available(
    app_factory: AppFactory, db_session: Session
) -> None:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": "nour@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    data = browser.get(PROGRESS).json()
    states = _states(data)
    assert (states["html"], states["javascript"], states["git"]) == ("done", "done", "available")
    assert data["target"] == "practitioner"
    before = db_session.scalar(select(func.count()).select_from(LevelCompletion))
    my_roadmap_seed.seed(db_session)
    assert db_session.scalar(select(func.count()).select_from(LevelCompletion)) == before


def test_the_progress_read_runs_a_fixed_number_of_statements(
    student: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as few:
        assert student.get(PROGRESS).status_code == 200
    path = _insert_path(db_session, slug="many-topics")
    for n in range(1, 13):
        db_session.add(
            Topic(
                path_id=path.id,
                slug=f"t{n}",
                kind="topic",
                title_ar="ت",
                title_en="T",
                short_title_ar="ت",
                short_title_en="T",
                step=n,
                step_position=1,
            )
        )
    db_session.flush()
    with _count_statements(engine) as many:
        assert student.get("/api/me/paths/many-topics/progress").status_code == 200
    assert len(many) == len(few)
