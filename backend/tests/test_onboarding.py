"""Onboarding answers and the suggested path (spec item `onboarding`, feature `questions`)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.onboarding.models import OnboardingAnswer, PathTarget
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_path_target import fresh_auth_buckets as fresh_auth_buckets
from tests.test_path_target import other_student as other_student
from tests.test_path_target import student as student

pytestmark = pytest.mark.usefixtures("no_seeded_targets")

ROUTE = "/api/onboarding"
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}


def _target(browser: TestClient, slug: str) -> str | None:
    value: str | None = browser.get(f"/api/me/paths/{slug}/target").json()["depth"]
    return value


def test_signed_out_gets_401_and_a_put_needs_the_csrf_token(
    app_factory: AppFactory, student: TestClient
) -> None:
    visitor = with_csrf(client_for(app_factory()))
    for response in (visitor.get(ROUTE), visitor.put(ROUTE, json={})):
        assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)
    bare = client_for(app_factory())
    bare.cookies.update(student.cookies)
    response = bare.put(ROUTE, json={})
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_full_answers_are_saved_read_back_and_set_the_target(student: TestClient) -> None:
    assert student.get(ROUTE).json() == {
        "completed": False, "goal": None, "experience": None,
        "depth": None, "skipped": False, "path": None,
    }  # fmt: skip
    body = {"goal": "data", "experience": "some", "depth": "practitioner"}
    response = student.put(ROUTE, json=body)
    assert response.status_code == 200
    result = response.json()
    assert result["depth"] == "practitioner"
    assert result["suggestion"]["slug"] == "data-analysis"
    assert result["suggestion"]["matched"] is True
    assert set(result["suggestion"]["title"]) == {"ar", "en"}
    assert student.get(ROUTE).json() == {
        "completed": True, "goal": "data", "experience": "some",
        "depth": "practitioner", "skipped": False, "path": "data-analysis",
    }  # fmt: skip
    assert _target(student, "data-analysis") == "practitioner"


def test_skipping_saves_essentials(student: TestClient) -> None:
    response = student.put(ROUTE, json={"goal": "web"})
    assert response.json()["depth"] == "essentials"
    state = student.get(ROUTE).json()
    assert (state["skipped"], state["depth"], state["goal"]) == (True, None, "web")
    assert _target(student, "web-development") == "essentials"


@pytest.mark.parametrize(
    ("goal", "slug", "matched"),
    [
        ("web", "web-development", True),
        ("data", "data-analysis", True),
        ("mobile", "web-development", False),
        ("ui", "web-development", False),
        ("cloud", "web-development", False),
        ("unsure", "web-development", True),
        (None, "web-development", True),
    ],
)
def test_the_goal_picks_the_path(
    student: TestClient, goal: str | None, slug: str, matched: bool
) -> None:
    suggestion = student.put(ROUTE, json={"goal": goal}).json()["suggestion"]
    assert (suggestion["slug"], suggestion["matched"]) == (slug, matched)


def test_a_carried_path_beats_the_goal_and_a_stale_one_is_ignored(student: TestClient) -> None:
    carried = student.put(ROUTE, json={"goal": "web", "path": "data-analysis"}).json()
    assert carried["suggestion"]["slug"] == "data-analysis"
    for stale in ("no-such-path", "mobile-development"):
        result = student.put(ROUTE, json={"goal": "data", "path": stale}).json()
        assert result["suggestion"]["slug"] == "data-analysis"


@pytest.mark.parametrize(
    ("body", "field", "reason"),
    [
        ({"path": "Bad Slug"}, "path", "invalid_format"),
        ({"path": "a" * 65}, "path", "too_long"),
        ({"path": ""}, "path", "too_short"),
        ({"path": 3}, "path", "invalid_format"),
        ({"goal": "chef"}, "goal", "invalid_choice"),
        ({"experience": "expert"}, "experience", "invalid_choice"),
        ({"depth": "deep"}, "depth", "invalid_choice"),
        ({"depth": 2}, "depth", "invalid_choice"),
    ],
)
def test_bad_values_are_422_and_nothing_is_saved(
    student: TestClient, body: dict[str, object], field: str, reason: str
) -> None:
    response = student.put(ROUTE, json=body)
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")
    assert response.json()["fields"] == {field: reason}
    assert student.get(ROUTE).json()["completed"] is False


def test_extra_keys_are_refused(student: TestClient) -> None:
    response = student.put(ROUTE, json={"goal": "web", "account_id": 2})
    assert (response.status_code, response.json()["code"]) == (422, "validation_error")


def test_a_second_save_overwrites_answers_and_target(
    student: TestClient, db_session: Session
) -> None:
    student.put(ROUTE, json={"goal": "web", "experience": "beginner", "depth": "mastery"})
    student.put(ROUTE, json={"goal": "web", "depth": "practitioner"})
    state = student.get(ROUTE).json()
    assert (state["experience"], state["depth"]) == (None, "practitioner")
    assert _target(student, "web-development") == "practitioner"
    assert db_session.scalar(select(func.count()).select_from(OnboardingAnswer)) == 1
    assert db_session.scalar(select(func.count()).select_from(PathTarget)) == 1


def test_no_live_path_saves_answers_without_a_suggestion_or_target(
    student: TestClient, db_session: Session
) -> None:
    db_session.execute(update(Path).values(status="draft"))
    db_session.flush()
    response = student.put(ROUTE, json={"goal": "web", "depth": "mastery"})
    assert (response.status_code, response.json()) == (
        200, {"depth": "mastery", "suggestion": None},
    )  # fmt: skip
    state = student.get(ROUTE).json()
    assert (state["completed"], state["goal"], state["path"]) == (True, "web", None)
    assert db_session.scalar(select(func.count()).select_from(PathTarget)) == 0


def test_accounts_keep_separate_answers(student: TestClient, other_student: TestClient) -> None:
    student.put(ROUTE, json={"goal": "data", "depth": "mastery"})
    assert other_student.get(ROUTE).json()["completed"] is False
    other_student.put(ROUTE, json={"goal": "web", "depth": "essentials"})
    assert student.get(ROUTE).json()["goal"] == "data"
    assert _target(student, "data-analysis") == "mastery"


def test_the_log_line_has_no_answers(student: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level("INFO", logger="app.onboarding.service"):
        student.put(ROUTE, json={"goal": "mobile", "experience": "some"})
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("onboarding.")]
    assert len(lines) == 1
    assert lines[0].endswith("skipped=True matched=False")
    assert "mobile" not in lines[0]
