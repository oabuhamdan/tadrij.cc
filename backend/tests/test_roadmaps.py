"""GET /api/paths (spec feature 1 `roadmaps`): the catalogue, its rules and its tables."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock
from app.core.discovery import discover_seeds
from app.roadmaps.models import Path
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, with_csrf


def _insert_path(session: Session, **overrides: Any) -> Path:
    """A valid live path with `overrides`, flushed (so a bad value raises IntegrityError)."""
    owner = session.scalars(select(Trainer).where(Trainer.slug == "layla-haddad")).one()
    values: dict[str, Any] = {
        "slug": "test-path",
        "title_ar": "ت",
        "title_en": "T",
        "summary_ar": "ملخص",
        "summary_en": "Summary",
        "status": "live",
        "audience": "beginner",
        "cover_kind": "web",
        "owner_id": owner.id,
        "hours_essentials": 5,
        "hours_practitioner": 10,
        "hours_mastery": 20,
        "display_order": 9,
        "created_at": clock.now(),
        "updated_at": clock.now(),
    }
    values.update(overrides)
    path = Path(**values)
    session.add(path)
    session.flush()
    return path


def _slugs(client: TestClient, query: str = "") -> list[str]:
    return [item["slug"] for item in client.get(f"/api/paths{query}").json()["items"]]


def test_the_seeded_catalogue_lists_live_before_coming_soon(client: TestClient) -> None:
    body = client.get("/api/paths").json()
    assert body["total"] == 3
    assert [item["slug"] for item in body["items"]] == [
        "web-development",
        "data-analysis",
        "mobile-development",
    ]
    web = body["items"][0]
    assert web["title"] == {"ar": "تطوير الويب", "en": "Web Development"}
    assert web["status"] == "live"
    assert web["audience"] == "beginner"
    assert web["cover_kind"] == "web"
    assert web["hours"] == {"essentials": 22, "practitioner": 85, "mastery": 160}
    assert web["owner"] == {
        "slug": "layla-haddad",
        "name": {"ar": "ليلى حدّاد", "en": "Layla Haddad"},
        "portrait": "p01",
        "photo_url": None,
    }
    assert body["items"][1]["hours"] == {"essentials": 18, "practitioner": 60, "mastery": 120}


def test_a_coming_soon_card_shows_no_audience_hours_or_owner(
    client: TestClient, db_session: Session
) -> None:
    soon = _insert_path(db_session, slug="aaa-soon", status="coming_soon", display_order=0)
    assert soon.owner_id is not None  # the row has all of it
    card = client.get("/api/paths").json()["items"][2]
    assert card["slug"] == "aaa-soon"
    assert (card["audience"], card["hours"], card["owner"]) == (None, None, None)


def test_a_live_path_ranks_before_a_coming_soon_one_whatever_the_order(
    client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="aaa-soon", status="coming_soon", display_order=0)
    _insert_path(db_session, slug="zzz-live", display_order=99)
    assert _slugs(client) == [
        "web-development",
        "data-analysis",
        "zzz-live",
        "aaa-soon",
        "mobile-development",
    ]


def test_a_draft_is_never_listed(client: TestClient, db_session: Session) -> None:
    _insert_path(db_session, slug="hidden", status="draft", display_order=0)
    body = client.get("/api/paths").json()
    assert body["total"] == 3
    assert "hidden" not in _slugs(client)


def test_the_response_schema_has_no_ids_timestamps_or_display_order(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    fields = {
        name for model in ("PathCard", "Owner", "Hours") for name in schemas[model]["properties"]
    }
    assert fields.isdisjoint({"id", "owner_id", "created_at", "updated_at", "display_order"})
    assert schemas["PathCard"]["additionalProperties"] is False


def test_a_photo_key_becomes_a_media_url(client: TestClient, db_session: Session) -> None:
    layla = db_session.scalars(select(Trainer).where(Trainer.slug == "layla-haddad")).one()
    layla.photo = "trainers/layla.webp"
    db_session.flush()
    owner = client.get("/api/paths").json()["items"][0]["owner"]
    assert owner["photo_url"] == "https://picsum.photos/trainers/layla.webp"


def test_an_invalid_stored_photo_is_null_and_logged_by_slug_only(
    client: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    layla = db_session.scalars(select(Trainer).where(Trainer.slug == "layla-haddad")).one()
    layla.photo = "http://evil.example/x.png"
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        owner = client.get("/api/paths").json()["items"][0]["owner"]
    assert owner["photo_url"] is None
    assert "trainer layla-haddad" in caplog.text
    assert "evil.example" not in caplog.text


def test_pagination_gives_a_page_and_the_true_total(client: TestClient) -> None:
    body = client.get("/api/paths?limit=1").json()
    assert (len(body["items"]), body["total"], body["limit"]) == (1, 3, 1)
    assert client.get("/api/paths?offset=3").json()["items"] == []


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("limit=0", "limit"),
        ("limit=101", "limit"),
        ("offset=-1", "offset"),
        ("offset=10001", "offset"),
    ],
)
def test_out_of_range_paging_is_a_validation_error(
    client: TestClient, query: str, field: str
) -> None:
    response = client.get(f"/api/paths?{query}")
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"][field] == "out_of_range"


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


def test_the_statement_count_does_not_grow_with_the_paths(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as three:
        assert len(client.get("/api/paths").json()["items"]) == 3
    for n in range(3):
        _insert_path(db_session, slug=f"extra-{n}")
    with _count_statements(engine) as six:
        assert len(client.get("/api/paths").json()["items"]) == 6
    assert len(six) == len(three)


def test_a_post_needs_csrf_then_is_not_allowed(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    first = client.post("/api/paths")
    assert (first.status_code, first.json()["code"]) == (403, "csrf_failed")
    second = with_csrf(client).post("/api/paths")
    assert (second.status_code, second.json()["code"]) == (405, "method_not_allowed")


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    def snapshot() -> list[tuple[Any, ...]]:
        paths = db_session.scalars(select(Path).order_by(Path.slug)).all()
        trainers = db_session.scalars(select(Trainer).order_by(Trainer.slug)).all()
        return [
            *((p.id, p.slug, p.title_en, p.hours_mastery, p.owner_id, p.updated_at) for p in paths),
            *((t.id, t.slug, t.name_en, t.portrait, t.created_at) for t in trainers),
        ]

    before = snapshot()
    for step in discover_seeds():
        step.run(db_session)
    db_session.flush()
    assert snapshot() == before


@pytest.mark.parametrize(
    "overrides",
    [
        {"owner_id": None},
        {"hours_essentials": None, "hours_practitioner": None, "hours_mastery": None},
        {"audience": None},
        {"hours_essentials": 30, "hours_practitioner": 20},
        {"hours_practitioner": 30, "hours_mastery": 20},
        {"hours_essentials": 0},
        {"hours_mastery": 2001},
        {"hours_essentials": 5, "hours_practitioner": None},
        {"status": "coming_soon", "hours_practitioner": None, "hours_mastery": None},
        {"status": "draft", "hours_mastery": 3, "hours_practitioner": None},
        {"title_en": "   "},
        {"title_ar": ""},
        {"summary_en": " "},
        {"status": "archived"},
        {"cover_kind": "rust"},
        {"audience": "expert"},
        {"slug": "Bad Slug"},
        {"slug": "-bad"},
    ],
    ids=str,
)
def test_the_database_refuses_an_invalid_path(
    db_session: Session, overrides: dict[str, Any]
) -> None:
    with pytest.raises(IntegrityError):
        _insert_path(db_session, **overrides)


def test_the_database_accepts_the_hours_boundaries(db_session: Session) -> None:
    _insert_path(db_session, hours_essentials=1, hours_practitioner=1, hours_mastery=2000)


def test_the_database_refuses_an_invalid_trainer(db_session: Session) -> None:
    for bad in ({"slug": "Bad"}, {"name_en": " "}, {"name_ar": ""}, {"portrait": "p13"}):
        values: dict[str, Any] = {
            "slug": "ok-trainer",
            "name_ar": "م",
            "name_en": "M",
            "portrait": "p03",
            "created_at": clock.now(),
        } | bad
        with pytest.raises(IntegrityError), db_session.begin_nested():
            db_session.add(Trainer(**values))
            db_session.flush()
