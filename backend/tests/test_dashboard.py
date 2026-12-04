"""The student dashboard `GET /api/me/dashboard` (spec item `student-panel`, feature `dashboard`).

The demo student (`nour@tadrij.example`) checks the seed; every other test signs up a fresh
student so progress never leaks between tests.
"""

import itertools
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core import clock
from app.onboarding.models import PathTarget
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_course_tracking import NOT_SIGNED_IN, _signed_in
from tests.test_courses import _count_statements
from tests.test_my_roadmap import (
    BASE,
    _complete,
    _delete_auth_buckets,
    _new_student,
)
from tests.test_roadmaps import _insert_path

DASHBOARD = "/api/me/dashboard"
FOCUS_FIELDS = {"path", "target", "effective_target", "percent", "next", "stops"}
STOP_FIELDS = {"slug", "title", "short_title", "description", "kind", "state", "percent"}
_extra = itertools.count(1)


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-up or sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


@pytest.fixture
def student(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a brand-new student (no target, no registration)."""
    return _new_student(app_factory)


@pytest.fixture
def nour(app_factory: AppFactory) -> TestClient:
    """A browser signed in as the demo student."""
    return _signed_in(app_factory, "nour@tadrij.example")


def _get(client: TestClient) -> dict[str, Any]:
    response = client.get(DASHBOARD)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _strip(body: dict[str, Any]) -> list[tuple[str, str]]:
    return [(stop["slug"], stop["state"]) for stop in body["focus"]["stops"]]


def _choose_react(student: TestClient) -> None:
    assert student.put(f"{BASE}/forks/fork/choice", json={"topic": "react"}).status_code == 200


def test_signed_out_is_refused(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    response = visitor.get(DASHBOARD)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_the_demo_student_sees_the_seeded_dashboard(nour: TestClient) -> None:
    body = _get(nour)
    assert set(body) == {"focus", "paths", "next_session", "deeper", "weekly"}
    focus = body["focus"]
    assert set(focus) == FOCUS_FIELDS
    assert focus["path"]["slug"] == "web-development"
    assert (focus["target"], focus["effective_target"]) == ("practitioner", "practitioner")
    progress = nour.get(f"{BASE}/progress").json()
    assert focus["percent"] == progress["percent"]
    assert focus["next"]["slug"] == progress["next"]["slug"] == "javascript"
    assert focus["next"]["depth"] == "practitioner"
    assert focus["next"]["kind"] == "topic" and focus["next"]["hours"] > 0
    assert _strip(body) == [
        ("html", "done"),
        ("javascript", "current"),
        ("git", "next"),
        ("fork", "later"),
        ("react", "later"),
    ]
    assert all(set(stop) == STOP_FIELDS for stop in focus["stops"])
    assert [(s["slug"], s["percent"]) for s in focus["stops"] if s["percent"] is not None] == [
        ("javascript", 50)
    ]
    assert [stop["kind"] for stop in focus["stops"]][3] == "fork"


def test_the_strip_starts_with_the_current_stop_for_a_new_student(student: TestClient) -> None:
    assert _strip(_get(student)) == [
        ("html", "current"),
        ("javascript", "next"),
        ("git", "later"),
        ("fork", "later"),
        ("react", "later"),
    ]


def test_the_current_stop_moves_to_the_middle_and_progress_follows(student: TestClient) -> None:
    before = _get(student)["focus"]["percent"]
    _complete(student, "html")
    _complete(student, "javascript")
    body = _get(student)
    assert _strip(body) == [
        ("html", "done"),
        ("javascript", "done"),
        ("git", "current"),
        ("fork", "next"),
        ("react", "later"),
    ]
    assert body["focus"]["percent"] > before
    assert body["focus"]["next"]["slug"] == "git"


def test_a_fork_can_be_current_and_unchosen_branches_are_left_out(student: TestClient) -> None:
    for topic in ("html", "javascript", "git"):
        _complete(student, topic)
    body = _get(student)
    assert body["focus"]["next"] == {
        **body["focus"]["next"],
        "slug": "fork",
        "kind": "fork",
        "depth": None,
        "hours": None,
    }
    assert _strip(body) == [
        ("javascript", "done"),
        ("git", "done"),
        ("fork", "current"),
        ("react", "next"),
        ("projects", "later"),
    ]
    assert [s["percent"] for s in body["focus"]["stops"]] == [None] * 5
    assert "node" not in {slug for slug, _ in _strip(body)}


def test_the_last_stop_is_clamped_to_the_end_of_the_route(student: TestClient) -> None:
    for topic in ("html", "javascript", "git"):
        _complete(student, topic)
    _choose_react(student)
    _complete(student, "react")
    _complete(student, "projects")
    assert _strip(_get(student)) == [
        ("fork", "done"),
        ("react", "done"),
        ("projects", "done"),
        ("deployment", "current"),
        ("milestone", "next"),
    ]


def test_with_everything_done_the_strip_is_the_last_five_with_no_current(
    student: TestClient,
) -> None:
    for topic in ("html", "javascript", "git"):
        _complete(student, topic)
    _choose_react(student)
    for topic in ("react", "projects", "deployment"):
        _complete(student, topic)
    body = _get(student)
    assert body["focus"]["next"] is None
    assert _strip(body) == [
        ("fork", "done"),
        ("react", "done"),
        ("projects", "done"),
        ("deployment", "done"),
        ("milestone", "done"),
    ]
    assert [s["kind"] for s in body["focus"]["stops"]][-1] == "milestone"


def test_lowering_the_target_changes_percent_and_next_but_not_done_stops(
    nour: TestClient,
) -> None:
    before = _get(nour)
    done_before = {slug for slug, state in _strip(before) if state == "done"}
    response = nour.put(f"{BASE}/target", json={"depth": "essentials"})
    assert response.status_code == 200
    after = _get(nour)
    assert after["focus"]["percent"] != before["focus"]["percent"]
    assert after["focus"]["next"]["slug"] == "git"
    done_after = {slug for slug, state in _strip(after) if state == "done"}
    assert done_before <= done_after


def test_raising_the_target_can_make_an_earlier_stop_current_again(student: TestClient) -> None:
    for topic in ("html", "javascript"):
        _complete(student, topic)
    assert student.put(f"{BASE}/target", json={"depth": "practitioner"}).status_code == 200
    body = _get(student)
    assert body["focus"]["next"]["slug"] == "html"
    assert _strip(body)[:2] == [("html", "current"), ("javascript", "next")]


def _tiny_path(db: Session, topics: int) -> None:
    """A live path of `topics` single-level topics in a row, targeted by every account."""
    path = _insert_path(db, slug=f"tiny-{topics}", display_order=0)
    for number in range(1, topics + 1):
        topic = Topic(
            path_id=path.id,
            slug=f"t{number}",
            kind="topic",
            title_ar="ع",
            title_en=f"T{number}",
            short_title_ar="ع",
            short_title_en=f"T{number}",
            step=number,
            step_position=1,
        )
        db.add(topic)
        db.flush()
        db.add(TopicLevel(topic_id=topic.id, depth=1, summary_ar="ملخص", summary_en="Sum", hours=2))
    db.flush()


@pytest.mark.parametrize(("topics", "expected"), [(3, 3), (5, 5)])
def test_short_routes_show_every_stop(
    student: TestClient, db_session: Session, topics: int, expected: int
) -> None:
    _tiny_path(db_session, topics)
    db_session.execute(update(Path).where(Path.slug.like("tiny-%")).values(display_order=0))
    db_session.execute(update(Path).where(~Path.slug.like("tiny-%")).values(display_order=5))
    db_session.flush()
    stops = _get(student)["focus"]["stops"]
    assert [s["slug"] for s in stops] == [f"t{n}" for n in range(1, expected + 1)]
    assert [s["state"] for s in stops][:2] == ["current", "next"]


def test_paths_are_the_targeted_live_paths_latest_first(nour: TestClient) -> None:
    paths = _get(nour)["paths"]
    assert [(p["slug"], p["target"]) for p in paths] == [
        ("web-development", "practitioner"),
        ("data-analysis", "essentials"),
    ]
    web, data = paths
    assert (web["percent"], web["started_topics"]) == (30, 2)
    assert web["next_title"]["en"] == "JavaScript basics"
    assert (data["percent"], data["started_topics"], data["next_title"]["en"]) == (0, 0, "Excel")


def test_paths_are_capped_and_the_statement_count_is_fixed(
    student: TestClient, db_session: Session, engine: Engine
) -> None:
    assert student.put(f"{BASE}/target", json={"depth": "essentials"}).status_code == 200
    with _count_statements(engine) as one:
        assert len(_get(student)["paths"]) == 1
    for n in range(12):
        path = _insert_path(db_session, slug=f"extra-{next(_extra)}-{n}")
        db_session.flush()
        _target_for_all(db_session, path.id, n)
    with _count_statements(engine) as many:
        assert len(_get(student)["paths"]) == 10
    assert len(many) == len(one)


def _target_for_all(db: Session, path_id: int, minutes: int) -> None:
    """Give every account a target on the path, saved `minutes` after the frozen now."""
    for account_id in db.scalars(select(Account.id)):
        db.add(
            PathTarget(
                account_id=account_id,
                path_id=path_id,
                depth=1,
                updated_at=clock.now() + timedelta(minutes=minutes),
            )
        )
    db.flush()


def test_next_session_is_the_soonest_registered_one(nour: TestClient) -> None:
    session = _get(nour)["next_session"]
    assert session["slug"] == "first-github-repo"
    assert session["join_url"] is None  # opens ten minutes before the start


@pytest.mark.usefixtures("no_seeded_registrations")
def test_next_session_is_null_without_registrations(nour: TestClient) -> None:
    assert _get(nour)["next_session"] is None


def test_the_demo_student_is_offered_to_go_deeper(nour: TestClient) -> None:
    deeper = _get(nour)["deeper"]
    assert deeper["path"]["slug"] == "web-development"
    assert deeper["topic"]["slug"] == "html"
    assert deeper["depth"] == "mastery"
    assert deeper["summary"]["en"]


def test_go_deeper_needs_a_written_level_beyond_the_target(student: TestClient) -> None:
    assert _get(student)["deeper"] is None
    assert student.put(f"{BASE}/target", json={"depth": "practitioner"}).status_code == 200
    _complete(student, "html")
    assert _get(student)["deeper"] is None  # practitioner is within the target
    assert student.put(f"{BASE}/target", json={"depth": "essentials"}).status_code == 200
    deeper = _get(student)["deeper"]
    assert (deeper["topic"]["slug"], deeper["depth"]) == ("html", "practitioner")


def test_go_deeper_follows_the_latest_completion(student: TestClient, db_session: Session) -> None:
    assert student.put(f"{BASE}/target", json={"depth": "essentials"}).status_code == 200
    _complete(student, "html")
    _complete(student, "javascript")
    assert _get(student)["deeper"]["topic"]["slug"] == "javascript"


def test_a_student_without_a_target_gets_the_first_live_path(student: TestClient) -> None:
    body = _get(student)
    assert body["paths"] == []
    focus = body["focus"]
    assert focus["path"]["slug"] == "web-development"
    assert (focus["target"], focus["effective_target"]) == (None, "essentials")


def test_with_no_live_path_the_focus_is_null(student: TestClient, db_session: Session) -> None:
    db_session.execute(update(Path).values(status="draft"))
    db_session.flush()
    body = _get(student)
    assert body["focus"] is None and body["paths"] == [] and body["deeper"] is None


def test_the_dashboard_is_scoped_to_the_session_account(
    nour: TestClient, student: TestClient
) -> None:
    assert _get(nour)["focus"]["percent"] == 30
    assert _get(student)["focus"]["percent"] == 0
    assert _get(student)["next_session"] is None


def test_the_statement_count_does_not_grow_with_progress(
    student: TestClient, engine: Engine
) -> None:
    with _count_statements(engine) as fresh:
        _get(student)
    for topic in ("html", "javascript", "git"):
        _complete(student, topic)
    with _count_statements(engine) as later:
        _get(student)
    assert len(later) == len(fresh)


def test_responses_carry_no_ids_or_emails(nour: TestClient) -> None:
    text = nour.get(DASHBOARD).text
    assert "nour@" not in text and '"id"' not in text and "account" not in text
