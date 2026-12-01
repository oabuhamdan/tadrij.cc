"""GET /api/trainers (spec feature 1 `trainer-directory`): the directory, filter and tables."""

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
from app.trainers.models import Trainer, TrainerExpertise, TrainerLink
from tests.conftest import field_id

ALL_SLUGS = [
    "layla-haddad",
    "sara-mansour",
    "omar-khatib",
    "yousef-ali",
    "reem-zoubi",
    "khaled-nasser",
    "rami-zayed",
]

LIVE_FIELDS: dict[str, Any] = {
    "audience": "beginner",
    "hours_essentials": 1,
    "hours_practitioner": 2,
    "hours_mastery": 3,
}


def _slugs(client: TestClient, query: str = "") -> list[str]:
    return [item["slug"] for item in client.get(f"/api/trainers{query}").json()["items"]]


def _trainer(session: Session, slug: str) -> Trainer:
    return session.scalars(select(Trainer).where(Trainer.slug == slug)).one()


def _new_trainer(session: Session, **overrides: Any) -> Trainer:
    values: dict[str, Any] = {
        "slug": "new-trainer",
        "name_ar": "م",
        "name_en": "M",
        "role_ar": "مدرّب",
        "role_en": "Trainer",
        "field_id": field_id(session, "data"),
        "display_order": 50,
        "created_at": clock.now(),
    } | overrides
    trainer = Trainer(**values)
    session.add(trainer)
    session.flush()
    return trainer


def test_the_directory_lists_the_seven_trainers_signed_out(client: TestClient) -> None:
    response = client.get("/api/trainers")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 7
    assert _slugs(client) == ALL_SLUGS
    layla = body["items"][0]
    assert layla == {
        "slug": "layla-haddad",
        "name": {"ar": "ليلى حدّاد", "en": "Layla Haddad"},
        "role": {"ar": "مهندسة واجهات أمامية", "en": "Front-end engineer"},
        "field": {
            "slug": "software",
            "name": {"ar": "تطوير البرمجيات", "en": "Software development"},
        },
        "portrait": "p01",
        "photo_url": None,
        "expertise": [
            {"ar": "JavaScript", "en": "JavaScript"},
            {"ar": "React", "en": "React"},
            {"ar": "إمكانية الوصول", "en": "Accessibility"},
        ],
        "owned_paths": [
            {"slug": "web-development", "title": {"ar": "تطوير الويب", "en": "Web Development"}}
        ],
    }


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("software", ["layla-haddad", "omar-khatib", "yousef-ali"]),
        ("data", ["sara-mansour", "reem-zoubi", "khaled-nasser"]),
        ("mechanical-engineering", ["rami-zayed"]),
        ("no-such-field", []),
    ],
)
def test_the_field_filter_keeps_one_field(
    client: TestClient, field: str, expected: list[str]
) -> None:
    body = client.get(f"/api/trainers?field={field}").json()
    assert [item["slug"] for item in body["items"]] == expected
    assert body["total"] == len(expected)


def test_sara_owns_the_data_path_and_others_own_none(client: TestClient) -> None:
    owned = {
        item["slug"]: [p["slug"] for p in item["owned_paths"]]
        for item in client.get("/api/trainers").json()["items"]
    }
    assert owned["sara-mansour"] == ["data-analysis"]
    assert owned["omar-khatib"] == []


@pytest.mark.parametrize(
    "query", ["field=Not_A_Slug", "field=", "limit=101", "limit=0", "offset=-1"]
)
def test_a_bad_query_is_a_validation_error_in_the_envelope(client: TestClient, query: str) -> None:
    response = client.get(f"/api/trainers?{query}")
    assert response.status_code == 422
    assert set(response.json()) >= {"code", "message", "fields"}


def test_the_page_limits_accept_their_boundaries(client: TestClient) -> None:
    assert len(_slugs(client, "?limit=1")) == 1
    assert len(_slugs(client, "?limit=100")) == 7
    assert _slugs(client, "?limit=2&offset=2") == ["omar-khatib", "yousef-ali"]


def test_a_coming_soon_or_draft_path_is_never_an_owned_path(
    client: TestClient, db_session: Session
) -> None:
    owner = _trainer(db_session, "omar-khatib")
    for status in ("coming_soon", "draft"):
        db_session.add(
            Path(
                slug=f"x-{status.replace('_', '-')}",
                title_ar="ت",
                title_en="T",
                summary_ar="م",
                summary_en="S",
                status=status,
                cover_url=None,
                field_id=field_id(db_session),
                owner_id=owner.id,
                created_at=clock.now(),
                updated_at=clock.now(),
            )
        )
    db_session.flush()
    items = client.get("/api/trainers?field=software").json()["items"]
    omar = next(item for item in items if item["slug"] == "omar-khatib")
    assert omar["owned_paths"] == []


def test_the_response_schema_has_no_ids_timestamps_or_display_order(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    fields = {
        name for model in ("TrainerCard", "OwnedPathRef") for name in schemas[model]["properties"]
    }
    assert fields.isdisjoint({"id", "created_at", "display_order", "owner_id", "trainer_id"})
    assert schemas["TrainerCard"]["additionalProperties"] is False


def test_a_photo_key_becomes_a_media_url(client: TestClient, db_session: Session) -> None:
    _trainer(db_session, "layla-haddad").photo = "trainers/layla.webp"
    db_session.flush()
    first = client.get("/api/trainers").json()["items"][0]
    assert first["photo_url"] == "https://picsum.photos/trainers/layla.webp"


def test_an_invalid_stored_photo_is_null_and_logged_by_slug_only(
    client: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    _trainer(db_session, "layla-haddad").photo = "http://evil.example/x.png"
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        body = client.get("/api/trainers").json()
    assert body["items"][0]["photo_url"] is None
    assert len(body["items"]) == 7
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


def test_the_statement_count_is_the_same_for_one_and_seven_trainers(
    client: TestClient, engine: Engine
) -> None:
    with _count_statements(engine) as one:
        assert len(client.get("/api/trainers?limit=1").json()["items"]) == 1
    with _count_statements(engine) as six:
        assert len(client.get("/api/trainers").json()["items"]) == 7
    assert len(six) == len(one)


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    def snapshot() -> list[tuple[Any, ...]]:
        trainers = db_session.scalars(select(Trainer).order_by(Trainer.slug)).all()
        tags = db_session.scalars(select(TrainerExpertise).order_by(TrainerExpertise.id)).all()
        links = db_session.scalars(select(TrainerLink).order_by(TrainerLink.id)).all()
        return [
            *((t.id, t.slug, t.role_en, t.field_id, t.display_order, t.bio_en) for t in trainers),
            *((e.id, e.trainer_id, e.position, e.label_en) for e in tags),
            *((link.id, link.trainer_id, link.kind, link.url) for link in links),
        ]

    before = snapshot()
    for step in discover_seeds():
        step.run(db_session)
    db_session.flush()
    assert snapshot() == before
    assert len(before) == 7 + 14 + 2


@pytest.mark.parametrize(
    "overrides",
    [
        {"role_en": " "},
        {"role_ar": ""},
        {"field_id": 999_999},
        {"years_experience": 61},
        {"years_experience": -1},
        {"bio_ar": "نبذة", "bio_en": None},
        {"bio_ar": " ", "bio_en": " "},
    ],
    ids=str,
)
def test_the_database_refuses_an_invalid_trainer(
    db_session: Session, overrides: dict[str, Any]
) -> None:
    with pytest.raises(IntegrityError):
        _new_trainer(db_session, **overrides)


def test_the_database_accepts_the_years_boundaries(db_session: Session) -> None:
    _new_trainer(db_session, slug="zero", years_experience=0)
    _new_trainer(db_session, slug="sixty", years_experience=60)


def test_the_database_refuses_invalid_expertise_and_links(db_session: Session) -> None:
    trainer = _new_trainer(db_session)
    bad_rows: list[Any] = [
        TrainerExpertise(trainer_id=trainer.id, position=0, label_ar="ع", label_en="E"),
        TrainerExpertise(trainer_id=trainer.id, position=11, label_ar="ع", label_en="E"),
        TrainerExpertise(trainer_id=trainer.id, position=1, label_ar=" ", label_en="E"),
        TrainerLink(trainer_id=trainer.id, kind="github", url="http://github.com/x"),
        TrainerLink(trainer_id=trainer.id, kind="myspace", url="https://myspace.com/x"),
    ]
    for row in bad_rows:
        with pytest.raises(IntegrityError), db_session.begin_nested():
            db_session.add(row)
            db_session.flush()


def test_the_database_refuses_duplicate_positions_and_kinds(db_session: Session) -> None:
    trainer = _new_trainer(db_session)
    db_session.add_all(
        [
            TrainerExpertise(trainer_id=trainer.id, position=1, label_ar="ع", label_en="E"),
            TrainerLink(trainer_id=trainer.id, kind="github", url="https://github.com/x"),
        ]
    )
    db_session.flush()
    duplicates: list[Any] = [
        TrainerExpertise(trainer_id=trainer.id, position=1, label_ar="ف", label_en="F"),
        TrainerLink(trainer_id=trainer.id, kind="github", url="https://github.com/y"),
    ]
    for row in duplicates:
        with pytest.raises(IntegrityError), db_session.begin_nested():
            db_session.add(row)
            db_session.flush()


# --- GET /api/trainers/{slug} (spec feature 2 `trainer-profile`) ---


def test_layla_profile_is_public_and_complete(client: TestClient, db_session: Session) -> None:
    response = client.get("/api/trainers/layla-haddad")
    assert response.status_code == 200
    body = response.json()
    assert body["name"]["en"] == "Layla Haddad"
    assert body["years_experience"] == 9
    assert body["bio"]["en"].startswith("Layla taught herself")
    assert [link["kind"] for link in body["links"]] == ["linkedin", "github"]
    assert all(link["url"].startswith("https://") for link in body["links"])
    path = body["owned_paths"][0]
    assert path["summary"]["en"]
    assert path["topic_count"] == len(path["topics"]) == 9
    assert set(path["topics"][0]) == {"slug", "title"}
    assert set(body).isdisjoint({"id", "created_at", "display_order", "owner_id"})


@pytest.mark.parametrize("slug", ["nobody", "bad_slug", "Layla-Haddad", "a" * 65, "-x"])
def test_an_unknown_or_malformed_slug_is_404_in_the_envelope(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/trainers/{slug}")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "trainer_not_found"
    assert set(body) == {"code", "message", "fields"}


def test_a_trainer_without_bio_links_or_paths_has_empty_values(client: TestClient) -> None:
    body = client.get("/api/trainers/omar-khatib").json()
    assert body["bio"] is None
    assert body["links"] == []
    assert body["owned_paths"] == []
    assert body["years_experience"] is None


def test_a_stored_non_https_link_is_dropped_and_logged_by_slug(
    client: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    trainer = _trainer(db_session, "layla-haddad")
    link = db_session.scalars(
        select(TrainerLink).where(
            TrainerLink.trainer_id == trainer.id, TrainerLink.kind == "github"
        )
    ).one()
    link.url = "https://user:pw@evil.example/x"
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        body = client.get("/api/trainers/layla-haddad").json()
    assert [item["kind"] for item in body["links"]] == ["linkedin"]
    assert "trainer layla-haddad" in caplog.text
    assert "evil.example" not in caplog.text


def test_only_live_paths_and_topic_stops_are_returned(
    client: TestClient, db_session: Session
) -> None:
    owner = _trainer(db_session, "omar-khatib")
    paths = {}
    for status in ("live", "coming_soon"):
        paths[status] = Path(
            slug=f"own-{status.replace('_', '-')}",
            title_ar="ت",
            title_en="T",
            summary_ar="م",
            summary_en="S",
            status=status,
            cover_url=None,
            field_id=field_id(db_session),
            owner_id=owner.id,
            **(LIVE_FIELDS if status == "live" else {}),
            created_at=clock.now(),
            updated_at=clock.now(),
        )
        db_session.add(paths[status])
    db_session.flush()
    for position, kind in enumerate(("topic", "fork", "milestone"), start=1):
        db_session.add(
            Topic(
                path_id=paths["live"].id,
                slug=f"s{position}",
                kind=kind,
                title_ar="ع",
                title_en=f"Stop {position}",
                short_title_ar="ع",
                short_title_en="S",
                step=position,
                step_position=1,
            )
        )
    db_session.flush()
    owned = client.get("/api/trainers/omar-khatib").json()["owned_paths"]
    assert [p["slug"] for p in owned] == ["own-live"]
    assert owned[0]["topic_count"] == 1
    assert owned[0]["topics"][0]["title"]["en"] == "Stop 1"


def test_the_profile_statement_count_does_not_grow_with_paths(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as one:
        client.get("/api/trainers/layla-haddad")
    owner = _trainer(db_session, "layla-haddad")
    db_session.add(
        Path(
            slug="second-path",
            title_ar="ت",
            title_en="T",
            summary_ar="م",
            summary_en="S",
            status="live",
            cover_url=None,
            field_id=field_id(db_session),
            owner_id=owner.id,
            **LIVE_FIELDS,
            created_at=clock.now(),
            updated_at=clock.now(),
        )
    )
    db_session.flush()
    with _count_statements(engine) as two:
        body = client.get("/api/trainers/layla-haddad").json()
    assert len(body["owned_paths"]) == 2
    assert len(two) == len(one)
