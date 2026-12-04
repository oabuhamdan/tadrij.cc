"""Saved target depth per account and path (spec item `onboarding`, feature `target-depth`).

Sign-in counters commit on their own connection, so the fixture below clears the auth buckets
(prior art `tests/test_course_tracking.py`).
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.onboarding import targets
from app.onboarding.models import PathTarget
from app.onboarding.schemas import Depth
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_roadmaps import _insert_path

pytestmark = pytest.mark.usefixtures("no_seeded_targets")

SLUG = "web-development"
TARGET = f"/api/me/paths/{SLUG}/target"
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}
NOT_FOUND = {
    "code": "path_not_found",
    "message": "This path is not open yet or does not exist.",
    "fields": {},
}
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")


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


def test_signed_out_gets_401_even_with_a_bad_body(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    for response in (visitor.get(TARGET), visitor.put(TARGET, json={"depth": "mastery"})):
        assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)
    assert visitor.put(TARGET, json={}).status_code == 401


def test_a_put_without_the_csrf_token_is_refused(
    app_factory: AppFactory, student: TestClient
) -> None:
    bare = client_for(app_factory())
    bare.cookies.update(student.cookies)
    response = bare.put(TARGET, json={"depth": "mastery"})
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_nothing_saved_reads_null(student: TestClient) -> None:
    assert student.get(TARGET).json() == {"depth": None}


def test_saving_replaces_the_depth_in_one_row(student: TestClient, db_session: Session) -> None:
    saved = student.put(TARGET, json={"depth": "mastery"})
    assert (saved.status_code, saved.json()) == (200, {"depth": "mastery"})
    assert student.get(TARGET).json() == {"depth": "mastery"}
    assert student.put(TARGET, json={"depth": "practitioner"}).json() == {"depth": "practitioner"}
    assert student.get(TARGET).json() == {"depth": "practitioner"}
    assert [row.depth for row in db_session.scalars(select(PathTarget))] == [2]


def test_two_accounts_each_read_only_their_own(
    student: TestClient, other_student: TestClient
) -> None:
    student.put(TARGET, json={"depth": "mastery"})
    assert other_student.get(TARGET).json() == {"depth": None}
    other_student.put(TARGET, json={"depth": "essentials"})
    assert student.get(TARGET).json() == {"depth": "mastery"}
    assert other_student.get(TARGET).json() == {"depth": "essentials"}


@pytest.mark.parametrize("slug", ["nope", "mobile-development", "a" * 65, "Bad Slug", "-x"])
def test_an_unopened_or_malformed_path_is_one_404(student: TestClient, slug: str) -> None:
    for response in (
        student.get(f"/api/me/paths/{slug}/target"),
        student.put(f"/api/me/paths/{slug}/target", json={"depth": "mastery"}),
    ):
        assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_a_draft_path_is_a_404(student: TestClient, db_session: Session) -> None:
    _insert_path(db_session, slug="hidden", status="draft")
    assert student.get("/api/me/paths/hidden/target").status_code == 404


def test_the_depth_is_required_and_a_closed_enum(student: TestClient) -> None:
    cases = [
        ({}, "missing"),
        ({"depth": "expert"}, "invalid_choice"),
        ({"depth": 2}, "invalid_choice"),
        ({"depth": None}, "invalid_choice"),
    ]
    for body, reason in cases:
        response = student.put(TARGET, json=body)
        assert (response.status_code, response.json()["fields"]) == (422, {"depth": reason})
    extra = student.put(TARGET, json={"depth": "mastery", "account_id": 1})
    assert (extra.status_code, extra.json()["code"]) == (422, "validation_error")
    assert student.get(TARGET).json() == {"depth": None}


def test_the_targets_module_upserts_and_the_database_refuses_a_bad_depth(
    student: TestClient, db_session: Session
) -> None:
    path = db_session.scalars(select(Path).where(Path.slug == SLUG)).one()
    row = PathTarget(account_id=1, path_id=path.id, depth=4, updated_at=path.created_at)
    db_session.add(row)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()
    account_id = 1
    assert targets.get_target(db_session, account_id, path.id) is None
    targets.save_target(db_session, account_id, path.id, Depth.practitioner)
    targets.save_target(db_session, account_id, path.id, Depth.mastery)
    assert targets.get_target(db_session, account_id, path.id) is Depth.mastery
