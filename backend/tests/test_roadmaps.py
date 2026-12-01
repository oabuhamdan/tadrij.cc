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
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, field_id, with_csrf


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
        "cover_url": None,
        "field_id": field_id(session),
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
    assert body["total"] == 4
    assert [item["slug"] for item in body["items"]] == [
        "web-development",
        "data-analysis",
        "hvac-basics",
        "mobile-development",
    ]
    web = body["items"][0]
    assert web["title"] == {"ar": "تطوير الويب", "en": "Web Development"}
    assert web["status"] == "live"
    assert web["audience"] == "beginner"
    assert web["cover_url"] == "https://picsum.photos/seed/web-development/640/360"
    assert "cover_kind" not in web
    assert web["field"] == {
        "slug": "software",
        "name": {"ar": "تطوير البرمجيات", "en": "Software development"},
    }
    assert web["hours"] == {"essentials": 22, "practitioner": 85, "mastery": 160}
    assert web["owner"] == {
        "slug": "layla-haddad",
        "name": {"ar": "ليلى حدّاد", "en": "Layla Haddad"},
        "portrait": "p01",
        "photo_url": None,
    }
    assert body["items"][1]["hours"] == {"essentials": 18, "practitioner": 60, "mastery": 120}


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("software", ["web-development", "mobile-development"]),
        ("data", ["data-analysis"]),
        ("mechanical-engineering", ["hvac-basics"]),
        ("no-such-field", []),
    ],
)
def test_the_field_filter_keeps_one_field_and_an_unknown_one_is_empty(
    client: TestClient, field: str, expected: list[str]
) -> None:
    response = client.get(f"/api/paths?field={field}")
    assert response.status_code == 200
    assert [item["slug"] for item in response.json()["items"]] == expected
    assert response.json()["total"] == len(expected)


@pytest.mark.parametrize("query", ["field=", "field=Not_A_Slug", f"field={'a' * 65}"])
def test_a_malformed_field_filter_is_a_validation_error(client: TestClient, query: str) -> None:
    assert client.get(f"/api/paths?{query}").status_code == 422


def test_a_coming_soon_card_shows_no_audience_hours_or_owner(
    client: TestClient, db_session: Session
) -> None:
    soon = _insert_path(db_session, slug="aaa-soon", status="coming_soon", display_order=0)
    assert soon.owner_id is not None  # the row has all of it
    card = client.get("/api/paths").json()["items"][3]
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
        "hvac-basics",
        "zzz-live",
        "aaa-soon",
        "mobile-development",
    ]


def test_a_draft_is_never_listed(client: TestClient, db_session: Session) -> None:
    _insert_path(db_session, slug="hidden", status="draft", display_order=0)
    body = client.get("/api/paths").json()
    assert body["total"] == 4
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
    assert (len(body["items"]), body["total"], body["limit"]) == (1, 4, 1)
    assert client.get("/api/paths?offset=4").json()["items"] == []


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
        assert len(client.get("/api/paths").json()["items"]) == 4
    for n in range(3):
        _insert_path(db_session, slug=f"extra-{n}")
    with _count_statements(engine) as six:
        assert len(client.get("/api/paths").json()["items"]) == 7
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
        topics = db_session.scalars(select(Topic).order_by(Topic.path_id, Topic.slug)).all()
        return [
            *((p.id, p.slug, p.title_en, p.hours_mastery, p.owner_id, p.updated_at) for p in paths),
            *((t.id, t.slug, t.name_en, t.portrait, t.created_at) for t in trainers),
            *((o.id, o.path_id, o.slug, o.title_en, o.step, o.step_position) for o in topics),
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
            "role_ar": "مدرّب",
            "role_en": "Trainer",
            "field_id": field_id(db_session, "data"),
            "created_at": clock.now(),
        } | bad
        with pytest.raises(IntegrityError), db_session.begin_nested():
            db_session.add(Trainer(**values))
            db_session.flush()


# --- feature 2 `path-stops`: stop_count and steps --------------------------------------------


def _insert_topic(session: Session, path_slug: str, **overrides: Any) -> Topic:
    """A valid topic on `path_slug` with `overrides`, flushed (so a bad value raises)."""
    path = session.scalars(select(Path).where(Path.slug == path_slug)).one()
    values: dict[str, Any] = {
        "path_id": path.id,
        "slug": "extra",
        "kind": "topic",
        "title_ar": "ع",
        "title_en": "Extra",
        "short_title_ar": "ع",
        "short_title_en": "Extra",
        "step": 50,
        "step_position": 1,
    }
    values.update(overrides)
    topic = Topic(**values)
    session.add(topic)
    session.flush()
    return topic


def _step_titles(card: dict[str, Any], lang: str) -> list[list[str]]:
    return [[t["short_title"][lang] for t in step["topics"]] for step in card["steps"]]


def test_the_web_path_has_nine_stops_in_six_steps(client: TestClient) -> None:
    web = client.get("/api/paths").json()["items"][0]
    assert web["stop_count"] == 9
    assert _step_titles(web, "en") == [
        ["HTML and CSS"],
        ["JavaScript"],
        ["Git and GitHub"],
        ["React", "Node.js"],
        ["Projects", "Databases"],
        ["Deployment", "API"],
    ]
    assert _step_titles(web, "ar")[3] == ["React", "Node.js"]
    assert _step_titles(web, "ar")[4] == ["المشاريع", "قواعد البيانات"]


def test_the_data_path_has_five_stops_in_four_steps(client: TestClient) -> None:
    data = client.get("/api/paths").json()["items"][1]
    assert data["stop_count"] == 5
    assert _step_titles(data, "en") == [
        ["Excel"],
        ["SQL"],
        ["Python for data"],
        ["Power BI", "Statistics"],
    ]


def test_forks_and_milestones_are_neither_counted_nor_listed(
    client: TestClient, db_session: Session
) -> None:
    _insert_topic(db_session, "web-development", slug="fork-1", kind="fork", step=20)
    _insert_topic(db_session, "web-development", slug="done", kind="milestone", step=21)
    web = client.get("/api/paths").json()["items"][0]
    assert web["stop_count"] == 9
    assert len(web["steps"]) == 6


def test_a_coming_soon_card_has_no_stops_even_with_topic_rows(
    client: TestClient, db_session: Session
) -> None:
    _insert_topic(db_session, "mobile-development", slug="flutter")
    soon = client.get("/api/paths").json()["items"][3]
    assert (soon["stop_count"], soon["steps"]) == (0, [])


def test_the_stop_objects_carry_no_ids(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    for model in ("Step", "StopTopic"):
        assert schemas[model]["additionalProperties"] is False
    assert set(schemas["StopTopic"]["properties"]) == {"slug", "short_title"}
    assert set(schemas["Step"]["properties"]) == {"topics"}


@pytest.mark.parametrize(
    "overrides",
    [
        {"slug": "html"},
        {"slug": "other", "step": 1, "step_position": 1},
        {"step": 0},
        {"step": 201},
        {"step_position": 0},
        {"step_position": 21},
        {"kind": "chapter"},
        {"short_title_en": " "},
        {"short_title_ar": ""},
        {"title_en": " "},
        {"slug": "Bad Slug"},
    ],
    ids=str,
)
def test_the_database_refuses_an_invalid_topic(
    db_session: Session, overrides: dict[str, Any]
) -> None:
    with pytest.raises(IntegrityError):
        _insert_topic(db_session, "web-development", **overrides)


def test_the_database_accepts_the_step_boundaries(db_session: Session) -> None:
    _insert_topic(db_session, "web-development", slug="low", step=1, step_position=3)
    _insert_topic(db_session, "web-development", slug="high", step=200, step_position=20)


def test_the_stop_query_count_does_not_grow_with_the_paths(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as three:
        client.get("/api/paths")
    for n in range(3):
        _insert_path(db_session, slug=f"extra-{n}")
        _insert_topic(db_session, f"extra-{n}", slug="stop")
    with _count_statements(engine) as six:
        client.get("/api/paths")
    assert len(six) == len(three)


def test_the_non_tech_sample_path_is_live_in_mechanical_engineering(client: TestClient) -> None:
    """Decision "Any field": the HVAC sample has its field, owner, cover and four stops."""
    card = next(i for i in client.get("/api/paths").json()["items"] if i["slug"] == "hvac-basics")
    assert card["status"] == "live"
    assert card["field"]["slug"] == "mechanical-engineering"
    assert card["owner"]["slug"] == "rami-zayed"
    assert card["cover_url"] == "https://picsum.photos/seed/hvac-basics/640/360"
    assert card["stop_count"] == 4
