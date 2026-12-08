"""GET /api/paths/{slug}/map (feature `path-map`): the visitor's map, its rules and tables."""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.discovery import discover_seeds
from app.roadmap_map.models import PathLink, TopicLink, TopicProfile
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_roadmaps import _count_statements, _insert_path


def _map(client: TestClient, slug: str = "web-development") -> dict[str, Any]:
    response = client.get(f"/api/paths/{slug}/map")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def _topic(session: Session, path: Path, slug: str, step: int, kind: str = "topic") -> Topic:
    topic = Topic(
        path_id=path.id,
        slug=slug,
        kind=kind,
        title_ar="م",
        title_en="T",
        short_title_ar="م",
        short_title_en="T",
        step=step,
        step_position=1,
    )
    session.add(topic)
    session.flush()
    return topic


def test_the_web_map_has_header_links_and_nodes_in_route_order(client: TestClient) -> None:
    body = _map(client)
    assert body["title"]["en"] == "Web Development"
    assert body["hours"] == {"essentials": 22, "practitioner": 85, "mastery": 160}
    assert body["owner"]["slug"] == "layla-haddad"
    assert body["last_reviewed_on"] == "2026-09-28"
    assert body["topic_count"] == 9
    assert [link["kind"] for link in body["links"]] == ["discord", "telegram", "github"]
    assert body["links"][0]["url"] == "https://discord.gg/tadrij-web"
    nodes = {node["slug"]: node for node in body["nodes"]}
    assert len(nodes) == 11
    order = [(n["step"], n["step_position"]) for n in body["nodes"]]
    assert order == sorted(order)
    assert nodes["fork"]["kind"] == "fork"
    assert nodes["fork"]["comes_after"] == ["git"]
    assert nodes["milestone"]["comes_after"] == ["deployment", "apis"]
    assert nodes["html"]["comes_after"] == []
    assert (nodes["html"]["map_x"], nodes["html"]["map_y"]) == (110, 90)
    assert nodes["fork"]["description"]["ar"].startswith("هنا ينقسم الطريق")
    assert nodes["javascript"]["available_levels"] == 3


def test_the_data_map_has_seven_nodes(client: TestClient) -> None:
    body = _map(client, "data-analysis")
    assert (body["topic_count"], len(body["nodes"])) == (5, 7)
    assert len(body["links"]) == 1


def test_the_seeded_trail_stays_inside_one_path_and_has_no_cycle(db_session: Session) -> None:
    topics = {t.id: t for t in db_session.scalars(select(Topic))}
    links = db_session.scalars(select(TopicLink)).all()
    assert len(links) == 11 + 7 + 6
    after: dict[int, list[int]] = {}
    for link in links:
        assert topics[link.topic_id].path_id == topics[link.after_topic_id].path_id
        after.setdefault(link.topic_id, []).append(link.after_topic_id)

    def check(node: int, seen: frozenset[int]) -> None:
        assert node not in seen
        for parent in after.get(node, []):
            check(parent, seen | {node})

    for topic_id in topics:
        check(topic_id, frozenset())


def test_seeding_twice_changes_nothing_and_keeps_the_catalogue(
    client: TestClient, db_session: Session
) -> None:
    def snapshot() -> list[Any]:
        return [
            db_session.execute(select(PathLink.path_id, PathLink.position, PathLink.url)).all(),
            db_session.execute(select(TopicLink.topic_id, TopicLink.after_topic_id)).all(),
            db_session.execute(select(TopicProfile.topic_id, TopicProfile.map_x)).all(),
        ]

    before = sorted(map(sorted, snapshot()))
    for step in discover_seeds():
        step.run(db_session)
    assert sorted(map(sorted, snapshot())) == before
    cards = client.get("/api/paths").json()["items"]
    assert (cards[0]["stop_count"], len(cards[0]["steps"])) == (9, 6)


@pytest.mark.parametrize("slug", ["nope", "mobile-development", "a" * 65, "Web-Development", "-x"])
def test_an_unopened_or_malformed_path_is_one_404(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/paths/{slug}/map")
    assert response.status_code == 404
    assert response.json() == {
        "code": "path_not_found",
        "message": "This path is not open yet or does not exist.",
        "fields": {},
    }


def test_a_draft_path_is_a_404_and_a_64_character_slug_is_looked_up(
    client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="hidden", status="draft")
    assert client.get("/api/paths/hidden/map").status_code == 404
    _insert_path(db_session, slug="b" * 64)
    assert _map(client, "b" * 64)["nodes"] == []
    _insert_path(db_session, slug="c")
    assert _map(client, "c")["last_reviewed_on"] is None


def test_a_node_without_a_profile_has_null_position_and_description(
    client: TestClient, db_session: Session
) -> None:
    path = _insert_path(db_session, slug="bare")
    _topic(db_session, path, "first", 1)
    node = _map(client, "bare")["nodes"][0]
    assert (node["map_x"], node["map_y"], node["description"]) == (None, None, None)


def test_an_invalid_link_url_is_dropped_and_logged_by_slug_only(
    client: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    web = db_session.scalars(select(Path).where(Path.slug == "web-development")).one()
    link = db_session.scalars(select(PathLink).where(PathLink.path_id == web.id)).first()
    assert link is not None
    link.url = "http://evil.example/x"
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        links = _map(client)["links"]
    assert len(links) == 2
    assert "path web-development" in caplog.text
    assert "evil.example" not in caplog.text


def test_the_owner_photo_goes_through_media_url(client: TestClient, db_session: Session) -> None:
    web = db_session.scalars(select(Path).where(Path.slug == "web-development")).one()
    assert web.owner_id is not None
    from app.trainers.models import Trainer

    trainer = db_session.get(Trainer, web.owner_id)
    assert trainer is not None
    trainer.photo = "trainers/layla.webp"
    db_session.flush()
    assert _map(client)["owner"]["photo_url"] == "https://picsum.photos/trainers/layla.webp"


def test_an_unlisted_owner_is_not_named_and_costs_no_extra_statement(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    from app.trainers.models import Trainer

    web = db_session.scalars(select(Path).where(Path.slug == "web-development")).one()
    trainer = db_session.get(Trainer, web.owner_id)
    assert trainer is not None
    with _count_statements(engine) as listed_statements:
        listed = _map(client)
    assert listed["owner"]["slug"] == trainer.slug
    trainer.listed = False
    db_session.flush()
    db_session.expire_all()
    with _count_statements(engine) as unlisted_statements:
        unlisted = _map(client)
    assert unlisted["owner"] is None
    assert {k: v for k, v in unlisted.items() if k != "owner"} == {
        k: v for k, v in listed.items() if k != "owner"
    }
    assert len(unlisted_statements) == len(listed_statements)
    assert client.get(f"/api/trainers/{trainer.slug}").status_code == 404
    catalogue = client.get("/api/paths").json()
    assert "web-development" in [p["slug"] for p in catalogue["items"]]
    assert "/web-development" in client.get("/api/seo/sitemap.xml").text


def test_the_statement_count_does_not_grow_with_the_topics(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    path = _insert_path(db_session, slug="grow")
    for n in range(3):
        _topic(db_session, path, f"t{n}", n + 1)
    with _count_statements(engine) as three:
        assert len(_map(client, "grow")["nodes"]) == 3
    for n in range(3, 9):
        _topic(db_session, path, f"t{n}", n + 1)
    with _count_statements(engine) as nine:
        assert len(_map(client, "grow")["nodes"]) == 9
    assert len(nine) == len(three)


def test_the_response_schema_has_no_id_timestamp_or_display_order(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    for model in ("PathMap", "MapNode", "PathLinkOut"):
        assert schemas[model]["additionalProperties"] is False
        assert set(schemas[model]["properties"]).isdisjoint(
            {"id", "path_id", "topic_id", "created_at", "updated_at", "display_order"}
        )


def test_a_post_needs_csrf_then_is_not_allowed(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    first = client.post("/api/paths/web-development/map")
    assert (first.status_code, first.json()["code"]) == (403, "csrf_failed")
    second = with_csrf(client).post("/api/paths/web-development/map")
    assert (second.status_code, second.json()["code"]) == (405, "method_not_allowed")


def _refused(session: Session, row: object) -> None:
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(row)
        session.flush()


def test_the_database_refuses_bad_links_positions_and_trails(db_session: Session) -> None:
    web = db_session.scalars(select(Path).where(Path.slug == "web-development")).one()
    good: dict[str, Any] = {
        "path_id": web.id,
        "position": 9,
        "kind": "link",
        "label_ar": "رابط",
        "label_en": "a",
        "url": "https://example.com",
    }
    _refused(db_session, PathLink(**{**good, "position": 11}))
    _refused(db_session, PathLink(**{**good, "kind": "myspace"}))
    _refused(db_session, PathLink(**{**good, "label_en": "  "}))
    _refused(db_session, PathLink(**{**good, "position": 1}))  # duplicate (path, position)
    html = db_session.scalars(select(Topic).where(Topic.slug == "html")).first()
    assert html is not None
    _refused(db_session, TopicLink(topic_id=html.id, after_topic_id=html.id))
    git = db_session.scalars(select(Topic).where(Topic.slug == "git")).first()
    assert git is not None
    existing = db_session.scalars(select(TopicLink).limit(1)).one()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.execute(
            insert(TopicLink).values(
                topic_id=existing.topic_id, after_topic_id=existing.after_topic_id
            )
        )
    path = _insert_path(db_session, slug="coords")
    topic = _topic(db_session, path, "x", 1)
    _refused(db_session, TopicProfile(topic_id=topic.id, map_x=2001, map_y=0))
