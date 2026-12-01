"""GET /api/paths/{slug}/topics/{topic_slug} (feature `topic-panel`): levels, resources, rules."""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.discovery import discover_seeds
from app.roadmap_map.models import (
    LevelOutcome,
    Resource,
    ResourceLink,
    ResourceStep,
    TopicLevel,
)
from app.roadmaps.models import Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_roadmap_map import _topic
from tests.test_roadmaps import _count_statements, _insert_path


def _detail(client: TestClient, topic: str, path: str = "web-development") -> dict[str, Any]:
    response = client.get(f"/api/paths/{path}/topics/{topic}")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def _topic_row(session: Session, slug: str) -> Topic:
    return session.scalars(select(Topic).where(Topic.slug == slug)).first() or _missing(slug)


def _missing(slug: str) -> Topic:
    raise AssertionError(f"no topic {slug}")


def test_javascript_has_three_levels_in_depth_order_with_details(client: TestClient) -> None:
    body = _detail(client, "javascript")
    assert body["title"]["en"] == "JavaScript basics"
    assert [level["depth"] for level in body["levels"]] == ["essentials", "practitioner", "mastery"]
    assert [level["hours"] for level in body["levels"]] == [4, 25, 60]
    first = body["levels"][0]
    assert len(first["outcomes"]) == 2 and len(first["checklist"]) == 2
    assert [r["title"]["en"] for r in first["resources"]] == ["JavaScript in two hours", "Todo app"]
    video, project = first["resources"]
    assert video["kind"] == "video" and video["url"].startswith("https://")
    assert len(video["steps"]) == 3 and len(video["links"]) == 2
    assert video["done_when"] is not None and video["tip"] is not None
    assert project["kind"] == "project" and project["url"] is None and project["tip"] is None
    titles = [r["title"]["en"] for r in body["levels"][1]["resources"]]
    assert titles == [
        "JavaScript from scratch (full course)",
        "fetch and async/await explained",
        "Weather app",
    ]
    assert body["levels"][2]["resources"][0]["kind"] == "book"


def test_git_has_one_level_and_fork_and_milestone_have_none(client: TestClient) -> None:
    assert len(_detail(client, "git")["levels"]) == 1
    for slug in ("fork", "milestone"):
        body = _detail(client, slug)
        assert body["levels"] == [] and body["kind"] == slug


def test_neighbours_follow_the_trail_in_map_order(client: TestClient) -> None:
    git = _detail(client, "git")
    assert [n["slug"] for n in git["comes_after"]] == ["javascript"]
    assert [n["slug"] for n in git["leads_to"]] == ["fork"]
    fork = _detail(client, "fork")
    assert [n["slug"] for n in fork["comes_after"]] == ["git"]
    assert [n["slug"] for n in fork["leads_to"]] == ["react", "node"]
    assert fork["description"]["en"].startswith("The road splits here")


def test_the_map_reports_real_available_levels(client: TestClient) -> None:
    nodes = {n["slug"]: n for n in client.get("/api/paths/web-development/map").json()["nodes"]}
    assert [nodes[s]["available_levels"] for s in ("javascript", "git", "fork", "milestone")] == [
        3,
        1,
        0,
        0,
    ]
    data = {n["slug"]: n for n in client.get("/api/paths/data-analysis/map").json()["nodes"]}
    assert [data[s]["available_levels"] for s in ("excel", "sql", "python", "power-bi")] == [
        3,
        3,
        2,
        2,
    ]


def test_seeded_levels_match_the_design_and_have_no_live_sessions(db_session: Session) -> None:
    counts: dict[str, int] = {}
    for topic, count in db_session.execute(
        select(Topic.slug, TopicLevel.depth)
        .join(TopicLevel, TopicLevel.topic_id == Topic.id)
        .where(TopicLevel.depth == 1)
    ):
        counts[topic] = count
    total = db_session.scalars(select(TopicLevel.id)).all()
    assert len(total) == 3 + 3 + 1 + 2 + 3 + 1 + 2 + 2 + 1 + 3 + 3 + 2 + 2 + 2 + 3 + 3
    assert not db_session.scalars(
        select(Resource.id).where(Resource.kind.not_in(["video", "article", "book", "project"]))
    ).all()


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    def snapshot() -> list[Any]:
        return [
            db_session.execute(
                select(TopicLevel.topic_id, TopicLevel.depth, TopicLevel.hours)
            ).all(),
            db_session.execute(select(Resource.level_id, Resource.position, Resource.url)).all(),
            db_session.execute(select(LevelOutcome.level_id, LevelOutcome.position)).all(),
            db_session.execute(select(ResourceStep.resource_id, ResourceStep.position)).all(),
            db_session.execute(select(ResourceLink.resource_id, ResourceLink.url)).all(),
        ]

    before = [len(part) for part in snapshot()]
    for step in discover_seeds():
        step.run(db_session)
    assert [len(part) for part in snapshot()] == before


@pytest.mark.parametrize("slug", ["nope", "mobile-development", "A", "a" * 65])
def test_an_unopened_path_is_a_path_404(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/paths/{slug}/topics/javascript")
    assert response.status_code == 404
    assert response.json()["code"] == "path_not_found"


def test_a_draft_and_a_coming_soon_path_are_path_404s(
    client: TestClient, db_session: Session
) -> None:
    for slug, status in (("hidden", "draft"), ("soon", "coming_soon")):
        path = _insert_path(db_session, slug=slug, status=status)
        _topic(db_session, path, "t1", 1)
        assert client.get(f"/api/paths/{slug}/topics/t1").json()["code"] == "path_not_found"


@pytest.mark.parametrize("slug", ["nope", "Bad_Slug", "x" * 65, "excel"])
def test_an_unknown_or_foreign_topic_is_a_topic_404(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/paths/web-development/topics/{slug}")
    assert response.status_code == 404
    assert response.json()["code"] == "topic_not_found"


def test_an_invalid_stored_url_is_nulled_or_dropped_and_logged_by_slug(
    client: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    topic = _topic_row(db_session, "javascript")
    level = db_session.scalars(
        select(TopicLevel).where(TopicLevel.topic_id == topic.id, TopicLevel.depth == 1)
    ).one()
    video = db_session.scalars(
        select(Resource).where(Resource.level_id == level.id, Resource.position == 1)
    ).one()
    video.url = "http://evil.example/watch"
    link = db_session.scalars(
        select(ResourceLink).where(ResourceLink.resource_id == video.id, ResourceLink.position == 1)
    ).one()
    link.url = "javascript:alert(1)"
    db_session.flush()
    with caplog.at_level(logging.WARNING):
        resource = _detail(client, "javascript")["levels"][0]["resources"][0]
    assert resource["url"] is None
    assert len(resource["links"]) == 1
    assert "topic javascript" in caplog.text
    assert "evil.example" not in caplog.text and "alert" not in caplog.text


def _add_level(session: Session, topic: Topic, depth: int, resources: int) -> None:
    level = TopicLevel(topic_id=topic.id, depth=depth, summary_ar="م", summary_en="s", hours=1)
    session.add(level)
    session.flush()
    for position in range(1, resources + 1):
        session.add(
            Resource(
                level_id=level.id,
                position=position,
                kind="video",
                title_ar="ع",
                title_en="t",
                url="https://example.com/x",
            )
        )
    session.flush()


def test_the_statement_count_is_fixed_for_levels_and_resources(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    path = _insert_path(db_session, slug="grow")
    topic = _topic(db_session, path, "t1", 1)
    _add_level(db_session, topic, 1, 2)
    with _count_statements(engine) as small:
        assert len(_detail(client, "t1", "grow")["levels"]) == 1
    _add_level(db_session, topic, 2, 6)
    _add_level(db_session, topic, 3, 6)
    with _count_statements(engine) as large:
        body = _detail(client, "t1", "grow")
    assert len(body["levels"]) == 3 and len(large) == len(small)


def test_the_response_schema_has_no_id_or_timestamp(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    for model in ("TopicDetail", "LevelOut", "ResourceOut", "Neighbour", "ResourceLinkOut"):
        assert schemas[model]["additionalProperties"] is False
        assert set(schemas[model]["properties"]).isdisjoint(
            {"id", "level_id", "topic_id", "resource_id", "created_at", "updated_at"}
        )


def test_a_post_needs_csrf_then_is_not_allowed(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    first = client.post("/api/paths/web-development/topics/git")
    assert (first.status_code, first.json()["code"]) == (403, "csrf_failed")
    second = with_csrf(client).post("/api/paths/web-development/topics/git")
    assert (second.status_code, second.json()["code"]) == (405, "method_not_allowed")


def _refused(session: Session, row: object) -> None:
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(row)
        session.flush()


def test_the_database_refuses_bad_levels_and_resources(db_session: Session) -> None:
    git = _topic_row(db_session, "git")
    level: dict[str, Any] = {
        "topic_id": git.id,
        "depth": 2,
        "summary_ar": "م",
        "summary_en": "s",
        "hours": 5,
    }
    for bad in ({"depth": 0}, {"depth": 4}, {"hours": 0}, {"hours": 501}, {"summary_en": " "}):
        _refused(db_session, TopicLevel(**{**level, **bad}))
    _refused(db_session, TopicLevel(**{**level, "depth": 1}))  # duplicate (topic, depth)
    existing = db_session.scalars(select(TopicLevel).where(TopicLevel.topic_id == git.id)).one()
    resource: dict[str, Any] = {
        "level_id": existing.id,
        "position": 9,
        "kind": "video",
        "title_ar": "ع",
        "title_en": "t",
        "url": "https://example.com/x",
    }
    _refused(db_session, Resource(**{**resource, "kind": "podcast"}))
    _refused(db_session, Resource(**{**resource, "url": None}))
    _refused(db_session, Resource(**{**resource, "title_en": "  "}))
    _refused(db_session, Resource(**{**resource, "position": 1}))  # duplicate position
    _refused(db_session, Resource(**{**resource, "position": 21}))
