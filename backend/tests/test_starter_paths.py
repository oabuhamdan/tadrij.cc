"""The starter paths (`python -m app.starter_paths`): stored like any path, safe to re-run."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.media import validate_user_url
from app.roadmap_map.models import Resource
from app.roadmaps.models import Path, Topic
from app.starter_paths.importer import STARTER_PATHS, import_starter_paths

DEPTHS = ["essentials", "practitioner", "mastery"]


def _json(client: TestClient, url: str) -> dict[str, Any]:
    response = client.get(url)
    assert response.status_code == 200, url
    body: dict[str, Any] = response.json()
    return body


def test_starter_paths_open_as_live_maps_with_levels_and_https_resources(
    client: TestClient, db_session: Session
) -> None:
    assert import_starter_paths(db_session) == ["data-engineering", "seo-mastery"]
    for starter in STARTER_PATHS:
        map_ = _json(client, f"/api/paths/{starter.slug}/map")
        assert map_["owner"]["slug"] == "editorial-team"
        assert map_["topic_count"] == len(starter.topics) == 6
        assert [node["slug"] for node in map_["nodes"]] == [t.slug for t in starter.topics]
        hours = map_["hours"]
        assert (hours["essentials"], hours["practitioner"], hours["mastery"]) == starter.hours
        for topic in starter.topics:
            detail = _json(client, f"/api/paths/{starter.slug}/topics/{topic.slug}")
            assert [level["depth"] for level in detail["levels"]] == DEPTHS[: len(topic.levels)]
            for level in detail["levels"]:
                assert level["resources"], (topic.slug, level["depth"])
                assert all(resource["url"] for resource in level["resources"])


def test_every_resource_url_is_a_valid_https_address() -> None:
    urls = [
        resource.url
        for starter in STARTER_PATHS
        for topic in starter.topics
        for level in topic.levels
        for resource in level.resources
    ]
    for url in urls:
        assert url is not None and validate_user_url(url) == url


def test_running_the_import_twice_changes_nothing(db_session: Session) -> None:
    import_starter_paths(db_session)
    first = (
        db_session.scalar(select(func.count()).select_from(Topic)),
        db_session.scalar(select(func.count()).select_from(Resource)),
        db_session.scalar(select(func.count()).select_from(Path)),
    )
    import_starter_paths(db_session)
    second = (
        db_session.scalar(select(func.count()).select_from(Topic)),
        db_session.scalar(select(func.count()).select_from(Resource)),
        db_session.scalar(select(func.count()).select_from(Path)),
    )
    assert first == second
