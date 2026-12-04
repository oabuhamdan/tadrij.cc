"""Fields (spec feature 1 `fields`): the public list, the admin routes and the seed."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, delete, event, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.discovery import discover_seeds
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.fields.models import Field
from app.fields.schemas import AdminFieldRow, FieldRow
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, field_id, with_csrf

FIELDS = "/api/fields"
ADMIN_FIELDS = "/api/admin/fields"
NEW = {"name": {"ar": "الهندسة المدنية", "en": "Civil engineering"}}
BUCKETS = ("sign-in", "sign-in-email", "admin-write")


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


def _slugs(client: TestClient, url: str = FIELDS) -> list[str]:
    return [item["slug"] for item in client.get(url).json()["items"]]


def _named(en: str) -> dict[str, Any]:
    return {"name": {"ar": "ع", "en": en}}


def _statements(engine: Engine, client: TestClient, url: str) -> int:
    seen: list[str] = []

    def record(_c: Connection, _cur: Any, statement: str, *_rest: Any) -> None:
        seen.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        assert client.get(url).status_code == 200
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return len(seen)


def test_the_public_list_has_the_three_seeded_fields_with_visible_path_counts(
    client: TestClient,
) -> None:
    body = client.get(FIELDS).json()
    assert body["total"] == 3
    assert body["items"] == [
        {
            "slug": "software",
            "name": {"ar": "تطوير البرمجيات", "en": "Software development"},
            "path_count": 2,
        },
        {"slug": "data", "name": {"ar": "البيانات", "en": "Data"}, "path_count": 1},
        {
            "slug": "mechanical-engineering",
            "name": {"ar": "الهندسة الميكانيكية", "en": "Mechanical engineering"},
            "path_count": 1,
        },
    ]


def test_a_draft_path_is_not_counted_publicly_but_is_counted_for_admins(
    client: TestClient, admin: TestClient, db_session: Session
) -> None:
    now = clock.now()
    db_session.add(
        Path(
            slug="draft-in-mechanics",
            title_ar="م",
            title_en="M",
            summary_ar="م",
            summary_en="S",
            status="draft",
            cover_url=None,
            field_id=field_id(db_session, "mechanical-engineering"),
            created_at=now,
            updated_at=now,
        )
    )
    db_session.flush()
    assert client.get(FIELDS).json()["items"][2]["path_count"] == 1
    row = admin.get(ADMIN_FIELDS).json()["items"][2]
    assert (row["path_count"], row["draft_path_count"], row["trainer_count"]) == (1, 1, 1)


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_a_bad_page_query_is_422_in_the_envelope(client: TestClient, query: str) -> None:
    for url in (FIELDS,):
        response = client.get(f"{url}?{query}")
        assert response.status_code == 422
        assert set(response.json()) >= {"code", "message", "fields"}


def test_the_page_limits_accept_their_boundaries(client: TestClient) -> None:
    assert len(_slugs(client, f"{FIELDS}?limit=1")) == 1
    assert len(_slugs(client, f"{FIELDS}?limit=100")) == 3
    assert _slugs(client, f"{FIELDS}?limit=1&offset=2") == ["mechanical-engineering"]


def test_the_admin_list_adds_trainer_and_draft_counts(admin: TestClient) -> None:
    items = admin.get(ADMIN_FIELDS).json()["items"]
    assert [
        (i["slug"], i["path_count"], i["draft_path_count"], i["trainer_count"]) for i in items
    ] == [("software", 2, 0, 3), ("data", 1, 0, 3), ("mechanical-engineering", 1, 0, 1)]


def test_list_statement_counts_do_not_grow_with_fields(
    client: TestClient, admin: TestClient, engine: Engine
) -> None:
    urls = {FIELDS: client, ADMIN_FIELDS: admin}
    for url, who in urls.items():
        _statements(engine, who, url)  # warm: the first call loads the session
    before = {url: _statements(engine, who, url) for url, who in urls.items()}
    for number in range(3):
        admin.post(ADMIN_FIELDS, json=_named(f"Extra {number}"))
    after = {url: _statements(engine, who, url) for url, who in urls.items()}
    assert after == before


def test_creating_a_field_appends_it_with_a_slug_from_the_english_name(admin: TestClient) -> None:
    response = admin.post(ADMIN_FIELDS, json=NEW)
    assert response.status_code == 201, response.text
    assert response.json() == {
        "slug": "civil-engineering",
        "name": NEW["name"],
        "path_count": 0,
        "display_order": 4,
        "trainer_count": 0,
        "draft_path_count": 0,
    }
    assert admin.post(ADMIN_FIELDS, json=NEW).json()["slug"] == "civil-engineering-2"
    assert _slugs(admin, FIELDS)[-2:] == ["civil-engineering", "civil-engineering-2"]


def test_a_name_without_english_letters_falls_back_to_field(admin: TestClient) -> None:
    assert admin.post(ADMIN_FIELDS, json=_named("٣٣٣")).json()["slug"] == "field"


@pytest.mark.parametrize("length", [1, 60])
def test_names_of_the_boundary_lengths_are_accepted(admin: TestClient, length: int) -> None:
    body = {"name": {"ar": "ع" * length, "en": "a" * length}}
    assert admin.post(ADMIN_FIELDS, json=body).status_code == 201


@pytest.mark.parametrize(
    "body",
    [
        {"name": {"ar": "ع", "en": " "}},
        {"name": {"ar": "", "en": "E"}},
        {"name": {"ar": "ع" * 61, "en": "E"}},
        {"name": {"ar": "ع", "en": "e" * 61}},
        {"name": {"ar": "ع", "en": "bell\x07"}},
        {"name": {"ar": "ع"}},
        {**NEW, "extra": 1},
        {"name": {**NEW["name"], "extra": 1}},
        {},
    ],
    ids=str,
)
def test_bad_create_bodies_are_422(admin: TestClient, body: dict[str, Any]) -> None:
    response = admin.post(ADMIN_FIELDS, json=body)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_patch_renames_and_reorders(admin: TestClient) -> None:
    renamed = admin.patch(
        f"{ADMIN_FIELDS}/data", json={"name": {"ar": "علوم البيانات", "en": "Data science"}}
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == {"ar": "علوم البيانات", "en": "Data science"}
    assert renamed.json()["slug"] == "data"
    admin.patch(f"{ADMIN_FIELDS}/mechanical-engineering", json={"display_order": 0})
    assert _slugs(admin, FIELDS) == ["mechanical-engineering", "software", "data"]


@pytest.mark.parametrize("order", [0, 1000])
def test_display_order_accepts_its_boundaries(admin: TestClient, order: int) -> None:
    response = admin.patch(f"{ADMIN_FIELDS}/data", json={"display_order": order})
    assert response.status_code == 200 and response.json()["display_order"] == order


@pytest.mark.parametrize(
    "body",
    [{}, {"display_order": -1}, {"display_order": 1001}, {"name": None}, {"slug": "x"}],
    ids=str,
)
def test_bad_patch_bodies_are_422(admin: TestClient, body: dict[str, Any]) -> None:
    assert admin.patch(f"{ADMIN_FIELDS}/data", json=body).status_code == 422


@pytest.mark.parametrize("slug", ["no-such-field", "Bad_Slug", "x" * 200])
def test_an_unknown_or_malformed_slug_is_404(admin: TestClient, slug: str) -> None:
    for call in (
        admin.patch(f"{ADMIN_FIELDS}/{slug}", json={"display_order": 1}),
        admin.delete(f"{ADMIN_FIELDS}/{slug}"),
    ):
        assert call.status_code == 404 and call.json()["code"] == "field_not_found"


def _unused_field(db_session: Session) -> str:
    """Add a field no path or trainer uses (the seeded three all have both) and return its slug."""
    now = clock.now()
    db_session.add(
        Field(
            slug="unused",
            name_ar="ع",
            name_en="Unused",
            display_order=9,
            created_at=now,
            updated_at=now,
        )
    )
    db_session.flush()
    return "unused"


def test_an_unused_field_is_deleted(admin: TestClient, db_session: Session) -> None:
    slug = _unused_field(db_session)
    response = admin.delete(f"{ADMIN_FIELDS}/{slug}")
    assert response.status_code == 204 and response.content == b""
    assert slug not in _slugs(admin, FIELDS)
    assert db_session.scalar(select(func.count()).select_from(Field)) == 3


def test_a_field_in_use_is_refused_naming_what_uses_it(admin: TestClient) -> None:
    response = admin.delete(f"{ADMIN_FIELDS}/software")
    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "field_in_use"
    assert body["fields"] == {"paths": "2", "trainers": "3"}
    assert "software" in _slugs(admin, FIELDS)


def test_a_field_used_only_by_a_draft_path_is_still_in_use(
    admin: TestClient, db_session: Session
) -> None:
    slug = _unused_field(db_session)
    now = clock.now()
    db_session.add(
        Path(
            slug="draft-in-mechanics",
            title_ar="م",
            title_en="M",
            summary_ar="م",
            summary_en="S",
            status="draft",
            cover_url=None,
            field_id=field_id(db_session, slug),
            created_at=now,
            updated_at=now,
        )
    )
    db_session.flush()
    response = admin.delete(f"{ADMIN_FIELDS}/{slug}")
    assert response.status_code == 409 and response.json()["fields"] == {"paths": "1"}


def test_the_admin_routes_need_an_admin(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    student = _signed_in(app_factory, "ahmad@tadrij.example")
    owner = _signed_in(app_factory, "layla@tadrij.example")
    routes: list[tuple[str, str, dict[str, Any] | None]] = [
        ("get", ADMIN_FIELDS, None),
        ("post", ADMIN_FIELDS, NEW),
        ("patch", f"{ADMIN_FIELDS}/data", {"display_order": 1}),
        ("delete", f"{ADMIN_FIELDS}/data", None),
    ]
    for method, url, body in routes:
        kwargs: dict[str, Any] = {} if body is None else {"json": body}
        assert getattr(visitor, method)(url, **kwargs).json()["code"] == "not_signed_in", url
        for who in (student, owner):
            response = getattr(who, method)(url, **kwargs)
            assert response.status_code == 403 and response.json()["code"] == "forbidden", url


def test_the_public_list_needs_no_account(app_factory: AppFactory) -> None:
    visitor = client_for(app_factory())
    assert visitor.get(FIELDS).status_code == 200


def test_writes_need_csrf_and_are_rate_limited(admin: TestClient) -> None:
    token = admin.headers.pop("X-CSRF-Token")
    assert admin.post(ADMIN_FIELDS, json=NEW).json()["code"] == "csrf_failed"
    assert admin.patch(f"{ADMIN_FIELDS}/data", json={"display_order": 1}).status_code == 403
    assert admin.delete(f"{ADMIN_FIELDS}/data").json()["code"] == "csrf_failed"
    admin.headers["X-CSRF-Token"] = token
    codes = [
        admin.patch(f"{ADMIN_FIELDS}/data", json={"display_order": 1}).status_code
        for _ in range(40)
    ]
    assert 429 in codes


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    def snapshot() -> list[tuple[Any, ...]]:
        rows = db_session.scalars(select(Field).order_by(Field.slug)).all()
        return [(f.id, f.slug, f.name_en, f.name_ar, f.display_order) for f in rows]

    before = snapshot()
    for step in discover_seeds():
        step.run(db_session)
    db_session.flush()
    assert snapshot() == before
    assert len(before) == 3


def test_the_response_schema_has_no_ids_or_timestamps() -> None:
    for model in (FieldRow, AdminFieldRow):
        assert set(model.model_fields).isdisjoint({"id", "created_at", "updated_at"})
