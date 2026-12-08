"""Paths and owners for admins (spec feature 4 `path-owners`)."""

import logging
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, delete, event, select, update
from sqlalchemy.orm import Session

from app.admin_paths import seed as paths_seed
from app.auth.models import Account
from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmap_map.models import PathProfile
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, field_id, with_csrf

BUCKETS = ("sign-in", "sign-in-email", "admin-write")
PATHS = "/api/admin/paths"
WEB = "web-development"
FULL = {"owner": "layla-haddad", "audience": "beginner"}
HOURS = {"essentials": 10, "practitioner": 20, "mastery": 40}
NEW = {
    "title": {"ar": "مسار جديد", "en": "Brand new path"},
    "summary": {"ar": "ملخص", "en": "Sum"},
    "field": "software",
}


def _clear(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""
    _clear(engine)
    yield None
    _clear(engine)


def _signed_in(app_factory: AppFactory, email: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    return _signed_in(app_factory, "muna@tadrij.example")


def _row(client: TestClient, slug: str) -> dict[str, Any]:
    page = client.get(f"{PATHS}?limit=100").json()
    return next(item for item in page["items"] if item["slug"] == slug)


def _make_path(db_session: Session, slug: str, status: str, order: int) -> int:
    now = clock.now()
    path = Path(
        slug=slug,
        title_ar="م",
        title_en="P",
        summary_ar="م",
        summary_en="S",
        status=status,
        cover_url=None,
        field_id=field_id(db_session),
        display_order=order,
        created_at=now,
        updated_at=now,
    )
    db_session.add(path)
    db_session.commit()  # a refused request rolls back to here, so the row must survive it
    return path.id


def _free_trainer(db_session: Session) -> tuple[str, str]:
    """A trainer profile with an account that owns no path: (slug, account email)."""
    owners = select(Path.owner_id).where(Path.owner_id.is_not(None))
    row = db_session.execute(
        select(Trainer.slug, Account.email)
        .join(Account, Account.id == Trainer.user_id)
        .where(Trainer.id.not_in(owners))
        .order_by(Trainer.slug)
    ).first()
    assert row is not None
    return row[0], row[1]


def test_the_list_shows_the_seeded_paths_with_owner_and_backup(admin: TestClient) -> None:
    body = admin.get(PATHS).json()
    slugs = [item["slug"] for item in body["items"]]
    assert WEB in slugs and body["total"] == len(slugs)
    web = _row(admin, WEB)
    assert web["owner"]["slug"] == "layla-haddad" and web["owner"]["has_account"] is True
    assert web["backup_owner"]["slug"] == "omar-khatib"
    assert _row(admin, "data-analysis")["backup_owner"]["slug"] == "reem-zoubi"
    assert web["status"] == "live" and web["hours"] is not None
    assert web["students"] > 0 and web["topics"] > 0 and web["review_overdue"] is False
    assert "email" not in admin.get(PATHS).text


def test_the_list_pages(admin: TestClient) -> None:
    page = admin.get(f"{PATHS}?limit=1&offset=1").json()
    assert len(page["items"]) == 1 and page["total"] > 1
    for query in ("limit=0", "limit=101", "offset=-1"):
        assert admin.get(f"{PATHS}?{query}").status_code == 422


def test_students_and_topics_count_like_the_owner_screens(
    admin: TestClient, db_session: Session
) -> None:
    web = _row(admin, WEB)
    path_id = db_session.scalars(select(Path.id).where(Path.slug == WEB)).one()
    kinds = db_session.scalars(select(Topic.kind).where(Topic.path_id == path_id)).all()
    assert web["topics"] == sum(1 for kind in kinds if kind == "topic")
    layla = _signed_in_owner_overview(admin)
    assert web["students"] == layla


def _signed_in_owner_overview(admin: TestClient) -> int:
    """The owner overview's student count for web-development (its own definition)."""
    body = admin.get(f"/api/owner/paths/{WEB}/overview").json()
    students: int = body["kpis"]["students"]["value"]
    return students


@pytest.mark.parametrize(
    ("days_ago", "overdue", "late"), [(90, False, None), (91, True, 1), (109, True, 19)]
)
def test_a_live_review_is_late_after_ninety_days(
    admin: TestClient, db_session: Session, days_ago: int, overdue: bool, late: int | None
) -> None:
    reviewed = clock.today() - timedelta(days=days_ago)
    db_session.execute(update(PathProfile).values(last_reviewed_on=reviewed))
    row = _row(admin, WEB)
    assert (row["review_overdue"], row["review_overdue_days"]) == (overdue, late)
    assert row["last_reviewed_on"] == reviewed.isoformat()


def test_3_july_is_nineteen_days_late_on_the_frozen_day(
    admin: TestClient, db_session: Session
) -> None:
    db_session.execute(update(PathProfile).values(last_reviewed_on=date(2026, 7, 3)))
    assert clock.today() == date(2026, 10, 20)
    assert _row(admin, WEB)["review_overdue_days"] == 19


def test_never_reviewed_live_is_late_and_other_states_never(
    admin: TestClient, db_session: Session
) -> None:
    db_session.execute(update(PathProfile).values(last_reviewed_on=None))
    row = _row(admin, WEB)
    assert row["review_overdue"] is True and row["review_overdue_days"] is None
    _make_path(db_session, "paused-one", "coming_soon", 90)
    _make_path(db_session, "draft-one", "draft", 91)
    for slug in ("paused-one", "draft-one"):
        paused = _row(admin, slug)
        assert paused["review_overdue"] is False and paused["review_overdue_days"] is None


def test_owner_options_list_every_trainer(admin: TestClient, db_session: Session) -> None:
    body = admin.get(f"{PATHS}/owner-options?limit=100").json()
    assert body["total"] == db_session.scalars(select(Trainer.id)).all().__len__()
    by_slug = {item["slug"]: item for item in body["items"]}
    assert by_slug["layla-haddad"]["has_account"] is True
    assert set(by_slug["layla-haddad"]) == {"slug", "name", "has_account"}
    assert len(admin.get(f"{PATHS}/owner-options?limit=1").json()["items"]) == 1


def test_creating_makes_a_private_draft_at_the_end(admin: TestClient, client: TestClient) -> None:
    before = admin.get(PATHS).json()["total"]
    response = admin.post(PATHS, json=NEW)
    assert response.status_code == 201, response.text
    row = response.json()
    assert row["slug"] == "brand-new-path" and row["status"] == "draft"
    assert row["owner"] is None and row["hours"] is None and row["last_reviewed_on"] is None
    assert row["review_overdue"] is False and row["students"] == 0 and row["topics"] == 0
    assert admin.get(f"{PATHS}?limit=100").json()["items"][-1]["slug"] == "brand-new-path"
    assert admin.get(PATHS).json()["total"] == before + 1
    assert "brand-new-path" not in client.get("/api/paths?limit=100").text
    assert client.get("/api/paths/brand-new-path").status_code == 404
    assert admin.post(PATHS, json=NEW).json()["slug"] == "brand-new-path-2"


def test_a_title_without_letters_falls_back_to_path(admin: TestClient) -> None:
    body = {**NEW, "title": {"ar": "مسار", "en": "٣٣٣"}}
    assert admin.post(PATHS, json=body).json()["slug"] == "path"


@pytest.mark.parametrize(
    "body",
    [
        {**NEW, "title": {"ar": "", "en": "T"}},
        {**NEW, "title": {"ar": "ع", "en": "x" * 121}},
        {**NEW, "summary": {"ar": "", "en": "S"}},
        {**NEW, "summary": {"ar": "م", "en": "s" * 401}},
        {**NEW, "extra": 1},
        {"title": NEW["title"]},
    ],
)
def test_bad_create_bodies_are_422(admin: TestClient, body: dict[str, Any]) -> None:
    assert admin.post(PATHS, json=body).status_code == 422


@pytest.mark.parametrize("size", [(120, 400)])
def test_the_longest_texts_are_accepted(admin: TestClient, size: tuple[int, int]) -> None:
    title, summary = size
    body = {
        "title": {"ar": "ع" * title, "en": "a" * title},
        "summary": {"ar": "م" * summary, "en": "s" * summary},
        "cover_url": "seed/long/640/360",
        "field": "data",
    }
    assert admin.post(PATHS, json=body).status_code == 201


def test_rows_carry_their_field_and_create_files_the_path_in_the_chosen_one(
    admin: TestClient,
) -> None:
    assert _row(admin, "data-analysis")["field"] == {
        "slug": "data",
        "name": {"ar": "البيانات", "en": "Data"},
    }
    created = admin.post(PATHS, json={**NEW, "field": "mechanical-engineering"}).json()
    assert created["field"]["slug"] == "mechanical-engineering"


@pytest.mark.parametrize("field", ["no-such-field", "Bad_Slug", ""])
def test_create_with_an_unknown_field_is_422_invalid_choice(admin: TestClient, field: str) -> None:
    response = admin.post(PATHS, json={**NEW, "field": field})
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"] == {"field": "invalid_choice"}


def test_create_without_a_field_is_422(admin: TestClient) -> None:
    body = {key: value for key, value in NEW.items() if key != "field"}
    assert admin.post(PATHS, json=body).status_code == 422


def test_patch_moves_a_path_to_another_field(admin: TestClient) -> None:
    moved = admin.patch(f"{PATHS}/{WEB}", json={"field": "data"})
    assert moved.status_code == 200 and moved.json()["field"]["slug"] == "data"
    assert _row(admin, WEB)["field"]["slug"] == "data"
    unknown = admin.patch(f"{PATHS}/{WEB}", json={"field": "no-such-field"})
    assert unknown.status_code == 422 and unknown.json()["fields"] == {"field": "invalid_choice"}
    assert admin.patch(f"{PATHS}/{WEB}", json={"field": None}).status_code == 422


def test_changing_the_owner_moves_owner_panel_access(
    app_factory: AppFactory, admin: TestClient, db_session: Session
) -> None:
    slug, email = _free_trainer(db_session)
    layla = _signed_in(app_factory, "layla@tadrij.example")
    new_owner = _signed_in(app_factory, email)
    assert layla.get("/api/owner/paths").status_code == 200
    assert new_owner.get("/api/owner/paths").status_code == 403
    response = admin.patch(f"{PATHS}/{WEB}", json={"owner": slug, "backup_owner": "layla-haddad"})
    assert response.status_code == 200, response.text
    assert response.json()["owner"]["slug"] == slug
    assert response.json()["backup_owner"]["slug"] == "layla-haddad"
    owned = [item["slug"] for item in new_owner.get("/api/owner/paths").json()["items"]]
    assert owned == [WEB]
    assert layla.get(f"/api/owner/paths/{WEB}/overview").status_code == 403


def test_owner_and_backup_rules(admin: TestClient) -> None:
    same = admin.patch(f"{PATHS}/{WEB}", json={"backup_owner": "layla-haddad"})
    assert same.status_code == 422 and same.json()["code"] == "backup_same_as_owner"
    unknown = admin.patch(f"{PATHS}/{WEB}", json={"owner": "nobody-here"})
    assert unknown.status_code == 404 and unknown.json()["code"] == "trainer_not_found"
    unknown = admin.patch(f"{PATHS}/{WEB}", json={"backup_owner": "nobody-here"})
    assert unknown.json()["code"] == "trainer_not_found"


def test_a_backup_needs_an_owner(admin: TestClient, db_session: Session) -> None:
    _make_path(db_session, "ownerless", "draft", 95)
    response = admin.patch(f"{PATHS}/ownerless", json={"backup_owner": "omar-khatib"})
    assert response.status_code == 422 and response.json()["code"] == "backup_without_owner"
    both = admin.patch(f"{PATHS}/ownerless", json={"owner": "omar-khatib", "backup_owner": None})
    assert both.status_code == 200 and both.json()["backup_owner"] is None


def test_a_review_date_is_today_at_the_latest(admin: TestClient) -> None:
    today = clock.today()
    ok = admin.patch(f"{PATHS}/{WEB}", json={"reviewed_on": today.isoformat()})
    assert ok.status_code == 200 and ok.json()["last_reviewed_on"] == today.isoformat()
    assert ok.json()["review_overdue"] is False
    for bad in (today + timedelta(days=1), date(2019, 12, 31)):
        response = admin.patch(f"{PATHS}/{WEB}", json={"reviewed_on": bad.isoformat()})
        assert response.status_code == 422 and "reviewed_on" in response.json()["fields"]


def test_a_review_date_on_a_path_without_a_profile(admin: TestClient, db_session: Session) -> None:
    path_id = _make_path(db_session, "no-profile", "draft", 96)
    assert db_session.get(PathProfile, path_id) is None
    response = admin.patch(f"{PATHS}/no-profile", json={"reviewed_on": "2026-10-01"})
    assert response.json()["last_reviewed_on"] == "2026-10-01"


@pytest.mark.parametrize(
    ("hours", "valid"),
    [
        ((1, 1, 1), True),
        ((1, 2, 2000), True),
        ((0, 5, 9), False),
        ((5, 4, 9), False),
        ((5, 6, 5), False),
        ((1, 2, 2001), False),
    ],
)
def test_hours_grow_with_depth(admin: TestClient, hours: tuple[int, int, int], valid: bool) -> None:
    body = dict(zip(("essentials", "practitioner", "mastery"), hours, strict=True))
    response = admin.patch(f"{PATHS}/{WEB}", json={"hours": body})
    if valid:
        assert response.status_code == 200 and response.json()["hours"] == body
    else:
        assert response.status_code == 422 and response.json()["code"] == "invalid_hours"


@pytest.mark.parametrize("body", [{}, {"extra": 1}, {"status": None}, {"status": "gone"}])
def test_empty_or_bad_update_bodies_are_422(admin: TestClient, body: dict[str, Any]) -> None:
    assert admin.patch(f"{PATHS}/{WEB}", json=body).status_code == 422


def test_going_live_needs_owner_audience_and_hours(
    admin: TestClient, client: TestClient, db_session: Session
) -> None:
    _make_path(db_session, "fresh", "draft", 97)
    refused = admin.patch(f"{PATHS}/fresh", json={"status": "live"})
    assert refused.status_code == 409 and refused.json()["code"] == "path_incomplete"
    assert set(refused.json()["fields"]) == {"owner", "audience", "hours"}
    assert "fresh" not in client.get("/api/paths?limit=100").text
    admin.patch(f"{PATHS}/fresh", json={**FULL, "hours": HOURS})
    live = admin.patch(f"{PATHS}/fresh", json={"status": "live"})
    assert live.status_code == 200 and live.json()["status"] == "live"
    assert "fresh" in client.get("/api/paths?limit=100").text
    down = admin.patch(f"{PATHS}/fresh", json={"status": "draft"})
    assert down.json()["status"] == "draft"
    assert "fresh" not in client.get("/api/paths?limit=100").text


def test_a_live_path_keeps_its_owner(admin: TestClient) -> None:
    response = admin.patch(f"{PATHS}/{WEB}", json={"owner": None, "backup_owner": None})
    assert response.status_code == 409 and response.json()["fields"] == {
        "owner": "A live path needs an owner."
    }
    assert _row(admin, WEB)["owner"]["slug"] == "layla-haddad"


@pytest.mark.parametrize("slug", ["no-such-path", "Bad_Slug", "a" * 65])
def test_unknown_or_malformed_slugs_are_404(admin: TestClient, slug: str) -> None:
    response = admin.patch(f"{PATHS}/{slug}", json={"status": "draft"})
    assert response.status_code == 404 and response.json()["code"] == "path_not_found"


def test_updates_stamp_the_path(admin: TestClient, db_session: Session) -> None:
    admin.patch(f"{PATHS}/{WEB}", json={"audience": "advanced"})
    path = db_session.scalars(select(Path).where(Path.slug == WEB)).one()
    assert path.updated_at == clock.now() and path.audience == "advanced"


def test_writes_are_logged_with_ids_and_field_names_only(
    admin: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        admin.post(PATHS, json=NEW)
        admin.patch(f"{PATHS}/{WEB}", json={"owner": "reem-zoubi", "audience": "advanced"})
    text = caplog.text
    assert "admin.path_created" in text and "admin.path_updated" in text
    assert "fields=audience,owner" in text
    for secret in ("Brand new", "reem-zoubi", WEB, "@tadrij.example"):
        assert secret not in text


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
    urls = (PATHS, f"{PATHS}/owner-options")
    for url in urls:
        _statements(engine, admin, url)  # warm: the first call also loads the session
    before = {url: _statements(engine, admin, url) for url in urls}
    for number in range(3):
        _make_path(db_session, f"extra-{number}", "draft", 200 + number)
    after = {url: _statements(engine, admin, url) for url in urls}
    assert after == before


def test_every_route_needs_an_admin(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    student = _signed_in(app_factory, "ahmad@tadrij.example")
    owner = _signed_in(app_factory, "layla@tadrij.example")
    routes: list[tuple[str, str, dict[str, Any] | None]] = [
        ("get", PATHS, None),
        ("get", f"{PATHS}/owner-options", None),
        ("post", PATHS, NEW),
        ("patch", f"{PATHS}/{WEB}", {"status": "draft"}),
    ]
    for method, url, body in routes:
        kwargs: dict[str, Any] = {} if body is None else {"json": body}
        assert getattr(visitor, method)(url, **kwargs).json()["code"] == "not_signed_in", url
        for who in (student, owner):
            response = getattr(who, method)(url, **kwargs)
            assert response.status_code == 403 and response.json()["code"] == "forbidden", url


def test_writes_need_csrf_and_are_rate_limited(admin: TestClient) -> None:
    token = admin.headers.pop("X-CSRF-Token")
    assert admin.post(PATHS, json=NEW).json()["code"] == "csrf_failed"
    assert admin.patch(f"{PATHS}/{WEB}", json={"status": "draft"}).json()["code"] == "csrf_failed"
    admin.headers["X-CSRF-Token"] = token
    codes = [
        admin.patch(f"{PATHS}/{WEB}", json={"audience": "beginner"}).status_code for _ in range(40)
    ]
    assert 429 in codes


def test_seeding_twice_keeps_the_backups_and_an_admin_change(
    admin: TestClient, db_session: Session
) -> None:
    paths_seed.seed(db_session)
    paths_seed.seed(db_session)
    assert _row(admin, WEB)["backup_owner"]["slug"] == "omar-khatib"
    admin.patch(f"{PATHS}/{WEB}", json={"backup_owner": "reem-zoubi"})
    paths_seed.seed(db_session)
    assert _row(admin, WEB)["backup_owner"]["slug"] == "reem-zoubi"


MEDIA = "https://picsum.photos"
BAD_COVERS = [
    "http://picsum.photos/a.jpg",
    "javascript:alert(1)",
    "https://evil.example.com/a.jpg",
    "https://user:pw@picsum.photos/a.jpg",
    "https://127.0.0.1/a.jpg",
    "https://picsum.photos/a b.jpg",
    " https://picsum.photos/a.jpg",
    f"{MEDIA}/" + "a" * (2049 - len(MEDIA) - 1),
    "",
    "   ",
]


def test_create_accepts_a_cover_key_or_media_url_and_the_row_answers_a_full_url(
    admin: TestClient,
) -> None:
    keyed = admin.post(PATHS, json={**NEW, "cover_url": "seed/new/640/360"})
    assert keyed.status_code == 201 and keyed.json()["cover_url"] == f"{MEDIA}/seed/new/640/360"
    absolute = f"{MEDIA}/id/1/640/360.jpg"
    assert admin.post(PATHS, json={**NEW, "cover_url": absolute}).json()["cover_url"] == absolute
    assert admin.post(PATHS, json=NEW).json()["cover_url"] is None


def test_a_cover_url_of_2048_characters_passes(admin: TestClient) -> None:
    longest = f"{MEDIA}/" + "a" * (2048 - len(MEDIA) - 1)
    assert len(longest) == 2048
    assert admin.post(PATHS, json={**NEW, "cover_url": longest}).status_code == 201


@pytest.mark.parametrize("cover", BAD_COVERS)
def test_a_bad_cover_url_is_422_invalid_url_on_create_and_patch(
    admin: TestClient, cover: str
) -> None:
    created = admin.post(PATHS, json={**NEW, "cover_url": cover})
    assert created.status_code == 422 and created.json()["fields"] == {"cover_url": "invalid_url"}
    patched = admin.patch(f"{PATHS}/{WEB}", json={"cover_url": cover})
    assert patched.status_code == 422 and patched.json()["fields"] == {"cover_url": "invalid_url"}


def test_patch_sets_and_clears_a_cover(admin: TestClient) -> None:
    set_ = admin.patch(f"{PATHS}/{WEB}", json={"cover_url": "seed/other/640/360"})
    assert set_.status_code == 200 and set_.json()["cover_url"] == f"{MEDIA}/seed/other/640/360"
    cleared = admin.patch(f"{PATHS}/{WEB}", json={"cover_url": None})
    assert cleared.status_code == 200 and cleared.json()["cover_url"] is None
    assert _row(admin, WEB)["cover_url"] is None


def test_a_stored_cover_that_fails_the_media_check_is_null_and_logged(
    admin: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    db_session.execute(
        update(Path).where(Path.slug == WEB).values(cover_url="http://evil.example.com/a.jpg")
    )
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        listed = admin.get("/api/paths").json()
        assert admin.get(f"{PATHS}?limit=100").status_code == 200
    web = next(item for item in listed["items"] if item["slug"] == WEB)
    assert web["cover_url"] is None
    assert "evil.example.com" not in caplog.text and WEB in caplog.text


def test_a_path_titled_contributions_keeps_that_slug(admin: TestClient) -> None:
    """Only topic slugs reserve "contributions"; a path may still use it (ADR 0014)."""
    body = {**NEW, "title": {"ar": "مساهمات", "en": "Contributions"}}
    assert admin.post(PATHS, json=body).json()["slug"] == "contributions"


def test_a_draft_with_nothing_set_lists_what_blocks_going_live(
    admin: TestClient, db_session: Session
) -> None:
    _make_path(db_session, "bare", "draft", 300)
    go_live = _row(admin, "bare")["go_live"]
    assert go_live["ready"] is False and go_live["missing"] == ["owner", "audience", "hours"]
    assert go_live["advice"] == ["no_topics", "not_reviewed"]


def test_a_complete_draft_is_ready_and_a_live_path_too(
    admin: TestClient, db_session: Session
) -> None:
    _make_path(db_session, "whole", "draft", 301)
    patched = admin.patch(f"{PATHS}/whole", json={**FULL, "hours": HOURS})
    assert patched.json()["go_live"]["ready"] is True and patched.json()["go_live"]["missing"] == []
    assert _row(admin, WEB)["go_live"] == {"ready": True, "missing": [], "advice": []}


def test_advice_never_blocks_going_live(admin: TestClient, db_session: Session) -> None:
    _make_path(db_session, "advised", "draft", 302)
    owner = admin.patch(f"{PATHS}/advised", json={**FULL, "hours": HOURS}).json()["owner"]["slug"]
    db_session.execute(update(Trainer).where(Trainer.slug == owner).values(listed=False))
    db_session.commit()
    row = _row(admin, "advised")
    assert row["go_live"]["advice"] == ["no_topics", "owner_hidden", "not_reviewed"]
    live = admin.patch(f"{PATHS}/advised", json={"status": "live"})
    assert live.status_code == 200 and live.json()["go_live"]["ready"] is True


def test_go_live_adds_no_statement_per_row(admin: TestClient, db_session: Session) -> None:
    engine = db_session.get_bind()
    _statements(engine, admin, PATHS)
    _make_path(db_session, "count-1", "draft", 310)
    one = _statements(engine, admin, PATHS)
    for number in range(2, 26):
        _make_path(db_session, f"count-{number}", "draft", 310 + number)
    assert _statements(engine, admin, f"{PATHS}?limit=100") == one


def test_patch_changes_title_and_summary(admin: TestClient) -> None:
    body = {"title": {"ar": "عنوان", "en": "New title"}, "summary": {"ar": "ملخص", "en": "Sum"}}
    done = admin.patch(f"{PATHS}/{WEB}", json=body)
    assert done.status_code == 200 and done.json()["title"] == body["title"]
    assert done.json()["slug"] == WEB


@pytest.mark.parametrize(
    "body",
    [
        {"title": None},
        {"summary": None},
        {"title": {"ar": "", "en": "x"}},
        {"title": {"ar": "x", "en": "y" * 121}},
        {"summary": {"ar": "x", "en": "y" * 401}},
    ],
)
def test_bad_title_or_summary_is_422(admin: TestClient, body: dict[str, Any]) -> None:
    assert admin.patch(f"{PATHS}/{WEB}", json=body).status_code == 422
