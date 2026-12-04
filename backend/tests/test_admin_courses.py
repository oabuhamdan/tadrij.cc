"""Course approval and the live schedule (spec feature 2 `course-approval`)."""

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, delete, event, select
from sqlalchemy.orm import Session

from app.admin_courses import seed as courses_seed
from app.auth.models import Account
from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.courses.models import Course, Lesson
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, with_csrf

BUCKETS = ("sign-in", "sign-in-email", "admin-write")
COURSES = "/api/admin/courses"
LIVE = "/api/admin/live"
POWER_BI = "power-bi-step-by-step"
PUBLISHING = "publishing-online-for-beginners"


def _clear(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""
    _clear(engine)
    yield None
    _clear(engine)


def _signed_in(app_factory: AppFactory, who: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": f"{who}@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    return _signed_in(app_factory, "muna")


def _items(client: TestClient, url: str) -> list[dict[str, Any]]:
    response = client.get(url)
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def _public_slugs(client: TestClient) -> set[str]:
    return {item["slug"] for item in _items(client, "/api/courses?limit=100")}


def test_the_list_puts_waiting_courses_first_with_counts(admin: TestClient) -> None:
    body = admin.get(COURSES).json()
    assert body["counts"] == {"in_review": 2, "published": 6, "draft": 0}
    assert body["total"] == 8
    slugs = [item["slug"] for item in body["items"]]
    assert slugs[:2] == [POWER_BI, PUBLISHING]
    assert slugs[2] == "javascript-from-scratch"
    power_bi = body["items"][0]
    assert power_bi["lesson_count"] == 8 and power_bi["status"] == "in_review"
    assert power_bi["trainer"]["slug"] == "sara-mansour"
    assert power_bi["topic"]["path_slug"] == "data-analysis" and power_bi["topic"]["more"] == 0
    assert body["items"][1]["lesson_count"] == 5


def test_the_status_filter_and_paging(admin: TestClient) -> None:
    waiting = admin.get(f"{COURSES}?status=in_review").json()
    assert waiting["total"] == 2 and waiting["counts"]["published"] == 6
    assert admin.get(f"{COURSES}?status=draft").json()["items"] == []
    page = admin.get(f"{COURSES}?status=published&limit=2&offset=2").json()
    assert len(page["items"]) == 2 and page["total"] == 6


@pytest.mark.parametrize("query", ["status=nope", "limit=0", "limit=101", "offset=-1"])
def test_bad_list_queries_are_422(admin: TestClient, query: str) -> None:
    assert admin.get(f"{COURSES}?{query}").status_code == 422


def test_waiting_courses_are_not_public(client: TestClient) -> None:
    assert not {POWER_BI, PUBLISHING} & _public_slugs(client)
    assert client.get(f"/api/courses/{POWER_BI}").status_code == 404


def test_the_list_never_shows_lesson_urls(admin: TestClient) -> None:
    assert "youtube" not in admin.get(COURSES).text


def test_approving_publishes_stamps_and_makes_it_public(
    admin: TestClient, client: TestClient, db_session: Session
) -> None:
    response = admin.post(f"{COURSES}/{POWER_BI}/approve")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "published" and response.json()["review_note"] is None
    course = db_session.scalars(select(Course).where(Course.slug == POWER_BI)).one()
    assert course.reviewed_at == clock.now() and course.reviewed_by_account_id is not None
    reviewer = db_session.scalars(
        select(Account).where(Account.id == course.reviewed_by_account_id)
    ).one()
    assert reviewer.email == "muna@tadrij.example"
    assert POWER_BI in _public_slugs(client)
    assert client.get(f"/api/courses/{POWER_BI}").status_code == 200
    assert admin.get(COURSES).json()["counts"] == {"in_review": 1, "published": 7, "draft": 0}


def test_approving_twice_or_a_published_course_is_409(admin: TestClient) -> None:
    assert admin.post(f"{COURSES}/{POWER_BI}/approve").status_code == 200
    for slug in (POWER_BI, "git-and-github"):
        response = admin.post(f"{COURSES}/{slug}/approve")
        assert response.status_code == 409
        assert response.json()["code"] == "course_not_in_review"


def test_a_course_without_lessons_cannot_be_approved(
    admin: TestClient, db_session: Session
) -> None:
    course_id = db_session.scalars(select(Course.id).where(Course.slug == POWER_BI)).one()
    db_session.execute(delete(Lesson).where(Lesson.course_id == course_id))
    db_session.flush()
    response = admin.post(f"{COURSES}/{POWER_BI}/approve")
    assert response.status_code == 409 and response.json()["code"] == "course_incomplete"


@pytest.mark.parametrize("slug", ["no-such-course", "Bad_Slug", "a" * 65])
def test_unknown_or_malformed_slugs_are_404(admin: TestClient, slug: str) -> None:
    for url, body in (
        (f"{COURSES}/{slug}/approve", None),
        (f"{COURSES}/{slug}/request-changes", {"note": "x"}),
    ):
        response = admin.post(url, json=body)
        assert response.status_code == 404 and response.json()["code"] == "course_not_found"


@pytest.mark.parametrize("length", [1, 500])
def test_asking_for_changes_sends_it_to_draft_with_the_note(
    admin: TestClient, client: TestClient, length: int
) -> None:
    note = "ن" * length
    response = admin.post(f"{COURSES}/{PUBLISHING}/request-changes", json={"note": note})
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "draft" and response.json()["review_note"] == note
    assert PUBLISHING not in _public_slugs(client)
    assert admin.get(f"{COURSES}?status=draft").json()["items"][0]["review_note"] == note


@pytest.mark.parametrize("note", ["", "   ", "x" * 501])
def test_a_blank_or_long_note_is_422(admin: TestClient, note: str) -> None:
    response = admin.post(f"{COURSES}/{PUBLISHING}/request-changes", json={"note": note})
    assert response.status_code == 422 and "note" in response.json()["fields"]


def test_asking_for_changes_on_a_decided_course_is_409(admin: TestClient) -> None:
    assert (
        admin.post(f"{COURSES}/{PUBLISHING}/request-changes", json={"note": "Fix"}).status_code
        == 200
    )
    again = admin.post(f"{COURSES}/{PUBLISHING}/request-changes", json={"note": "Fix"})
    assert again.status_code == 409 and again.json()["code"] == "course_not_in_review"
    extra = admin.post(f"{COURSES}/{POWER_BI}/request-changes", json={"note": "Fix", "x": 1})
    assert extra.status_code == 422


def test_decisions_are_logged_with_ids_only(
    admin: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        admin.post(f"{COURSES}/{POWER_BI}/approve")
        admin.post(f"{COURSES}/{PUBLISHING}/request-changes", json={"note": "Secret note"})
    text = caplog.text
    assert "admin.course_approved" in text and "admin.course_changes_requested" in text
    assert POWER_BI not in text and "Secret note" not in text and "@tadrij.example" not in text


def test_the_live_list_states_on_the_frozen_day(admin: TestClient) -> None:
    body = admin.get(LIVE).json()
    states = {item["slug"]: item["state"] for item in body["items"]}
    assert states["first-github-repo"] == "today"
    assert states["html-css-intro"] == "ended_recorded"
    assert states["js-qa"] == "upcoming"
    assert all(item["state"] != "ended_no_recording" for item in body["items"])
    order = [item["starts_at"] for item in body["items"]]
    ended = [i for i in body["items"] if i["state"].startswith("ended")]
    upcoming = [i for i in body["items"] if not i["state"].startswith("ended")]
    assert body["items"][: len(upcoming)] == upcoming
    assert [i["starts_at"] for i in upcoming] == sorted(i["starts_at"] for i in upcoming)
    assert [i["starts_at"] for i in ended] == sorted((i["starts_at"] for i in ended), reverse=True)
    assert len(order) == body["total"]


def test_the_live_list_hides_links_and_counts_registrations(admin: TestClient) -> None:
    response = admin.get(LIVE)
    assert "zoom.us" not in response.text and "join_url" not in response.text
    assert "recording" not in response.text
    assert all(isinstance(item["registrations"], int) for item in response.json()["items"])


def test_the_live_when_filter_and_paging(admin: TestClient) -> None:
    upcoming = _items(admin, f"{LIVE}?when=upcoming")
    ended = _items(admin, f"{LIVE}?when=ended")
    assert {i["slug"] for i in ended} == {"html-css-intro", "excel-pivot-tables"}
    assert all(i["state"] in ("today", "upcoming") for i in upcoming)
    assert len(upcoming) + len(ended) == admin.get(LIVE).json()["total"]
    assert len(_items(admin, f"{LIVE}?limit=1&offset=1")) == 1
    for query in ("when=soon", "limit=0", "limit=101"):
        assert admin.get(f"{LIVE}?{query}").status_code == 422


def _statements(engine: Engine | Connection, client: TestClient, url: str) -> int:
    seen: list[str] = []

    def record(_c: object, _cur: object, statement: str, *_rest: object) -> None:
        if "SAVEPOINT" not in statement:  # the test harness's own savepoint bookkeeping
            seen.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        assert client.get(url).status_code == 200
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return len(seen)


def test_list_query_counts_do_not_grow_with_rows(admin: TestClient, db_session: Session) -> None:
    engine = db_session.get_bind()
    for url in (COURSES, LIVE):
        _statements(engine, admin, url)  # warm: the first call also loads the session
    before = {url: _statements(engine, admin, url) for url in (COURSES, LIVE)}
    trainer_id = db_session.scalars(select(Trainer.id).limit(1)).one()
    for number in range(3):
        db_session.add(
            Course(
                slug=f"extra-{number}",
                title_ar="ت",
                title_en="T",
                summary_ar="م",
                summary_en="S",
                about_ar="ع",
                about_en="A",
                trainer_id=trainer_id,
                cover_url=None,
                status="draft",
                display_order=200 + number,
                created_at=clock.now(),
                updated_at=clock.now(),
            )
        )
    db_session.flush()
    after = {url: _statements(engine, admin, url) for url in (COURSES, LIVE)}
    assert after == before


def test_every_route_needs_an_admin(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    student = _signed_in(app_factory, "ahmad")
    owner = _signed_in(app_factory, "layla")
    routes = [
        ("get", COURSES, None),
        ("get", LIVE, None),
        ("post", f"{COURSES}/{POWER_BI}/approve", None),
        ("post", f"{COURSES}/{POWER_BI}/request-changes", {"note": "x"}),
    ]
    for method, url, body in routes:
        assert getattr(visitor, method)(url, **_json(body)).json()["code"] == "not_signed_in", url
        for who in (student, owner):
            response = getattr(who, method)(url, **_json(body))
            assert response.status_code == 403 and response.json()["code"] == "forbidden", url


def _json(body: dict[str, str] | None) -> dict[str, Any]:
    return {} if body is None else {"json": body}


def test_writes_need_csrf_and_are_rate_limited(admin: TestClient) -> None:
    token = admin.headers.pop("X-CSRF-Token")
    assert admin.post(f"{COURSES}/{POWER_BI}/approve").json()["code"] == "csrf_failed"
    admin.headers["X-CSRF-Token"] = token
    codes = [admin.post(f"{COURSES}/{POWER_BI}/approve").status_code for _ in range(40)]
    assert 429 in codes


def test_seeding_twice_adds_the_two_courses_once(db_session: Session) -> None:
    courses_seed.seed(db_session)
    courses_seed.seed(db_session)
    waiting = db_session.scalars(select(Course.slug).where(Course.status == "in_review")).all()
    assert sorted(waiting) == [POWER_BI, PUBLISHING]
