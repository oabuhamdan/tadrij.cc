"""Owner API of the path editor, feature `editor-shell`: access, overview numbers, publish."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, select, update
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmap_map.models import PathProfile, Resource, ResourceLink, ResourceStep, TopicLevel
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"
DATA = "data-analysis"
FROZEN_DAY = "2026-10-20"
ERROR_KEYS = {"code", "message", "fields"}


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


@pytest.fixture
def sign_in(app_factory: AppFactory) -> Callable[[str | None], TestClient]:
    """A client of the app, signed in as the demo person (None stays a visitor)."""
    app = app_factory()

    def make(who: str | None) -> TestClient:
        client = with_csrf(client_for(app))
        if who is not None:
            response = client.post(
                "/api/auth/sign-in",
                json={
                    "email": f"{who}@tadrij.example",
                    "password": get_settings().demo_account_password,
                },
            )
            assert response.status_code == 200, response.text
            with_csrf(client)
        return client

    return make


def _editor(client: TestClient, slug: str = WEB) -> dict[str, object]:
    response = client.get(f"/api/owner/paths/{slug}/editor")
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


def _path_id(db: Session, slug: str) -> int:
    return db.scalars(select(Path.id).where(Path.slug == slug)).one()


# --- GET /api/owner/paths ---------------------------------------------------------------


def test_each_owner_lists_only_their_own_paths(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla").get("/api/owner/paths")
    sara = sign_in("sara").get("/api/owner/paths")
    assert [p["slug"] for p in layla.json()["items"]] == [WEB]
    assert [p["slug"] for p in sara.json()["items"]] == [DATA]
    assert layla.json()["total"] == 1
    assert set(layla.json()["items"][0]) == {"slug", "title", "status"}


def test_the_owner_list_refuses_everyone_else(sign_in: Callable[[str | None], TestClient]) -> None:
    for who, status in ((None, 401), ("nour", 403), ("muna", 403)):
        response = sign_in(who).get("/api/owner/paths")
        assert response.status_code == status, who
        assert set(response.json()) == ERROR_KEYS


def test_the_owner_list_is_paginated_with_bounds(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    assert layla.get("/api/owner/paths?limit=1&offset=0").json()["limit"] == 1
    assert layla.get("/api/owner/paths?limit=1&offset=1").json()["items"] == []
    for query in ("limit=0", "limit=51", "offset=-1", "offset=10001"):
        assert layla.get(f"/api/owner/paths?{query}").status_code == 422, query


# --- panels -----------------------------------------------------------------------------


def test_the_owner_panel_is_for_owners_only(sign_in: Callable[[str | None], TestClient]) -> None:
    def panels(who: str) -> list[str]:
        response = sign_in(who).get("/api/viewer")
        assert response.status_code == 200, response.text
        found: list[str] = response.json()["viewer"]["panels"]
        return found

    assert panels("layla") == ["student", "owner"]
    assert panels("sara") == ["student", "owner"]
    assert panels("nour") == ["student"]
    assert panels("muna") == ["student", "admin"]


# --- access on every route --------------------------------------------------------------


ROUTES = (
    ("get", "/api/owner/paths/web-development/editor"),
    ("post", "/api/owner/paths/web-development/publish"),
)


@pytest.mark.parametrize(("method", "url"), ROUTES)
def test_a_route_refuses_signed_out_students_and_other_owners(
    sign_in: Callable[[str | None], TestClient], method: str, url: str
) -> None:
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        response = getattr(sign_in(who), method)(url)
        assert response.status_code == status, who
        assert response.json()["code"] in {"not_signed_in", "forbidden"}


@pytest.mark.parametrize(("method", "url"), ROUTES)
def test_the_owner_and_an_admin_get_in(
    sign_in: Callable[[str | None], TestClient], method: str, url: str
) -> None:
    for who in ("layla", "muna"):
        assert getattr(sign_in(who), method)(url).status_code == 200, who


def test_a_write_without_a_csrf_token_is_refused(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    client.post(
        "/api/auth/sign-in",
        json={"email": "layla@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert client.post(f"/api/owner/paths/{WEB}/publish").status_code == 403


def test_an_unknown_slug_is_403_for_an_owner_and_404_for_an_admin(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    for slug in ("no-such-path", "Bad Slug", "x" * 65):
        owner = sign_in("layla").get(f"/api/owner/paths/{slug}/editor")
        admin = sign_in("muna").get(f"/api/owner/paths/{slug}/editor")
        assert owner.status_code == 403, slug
        assert admin.status_code == 404, slug
        assert admin.json()["code"] == "path_not_found"


# --- overview numbers -------------------------------------------------------------------


def test_the_overview_of_the_seeded_path_is_exact(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = _editor(sign_in("layla"))
    assert layla["slug"] == WEB
    assert layla["status"] == "live"
    assert layla["has_unpublished_changes"] is True
    assert layla["stats"] == {
        "topics": 9,
        "resources": 37,
        "unavailable_levels": 9,
        "resources_missing_details": 17,
    }
    assert layla["readiness_percent"] == 54
    sara = _editor(sign_in("sara"), DATA)
    assert sara["stats"] == {
        "topics": 5,
        "resources": 24,
        "unavailable_levels": 3,
        "resources_missing_details": 12,
    }
    assert sara["readiness_percent"] == 50


def test_nodes_come_in_route_order_with_their_parents(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    nodes = _editor(sign_in("layla"))["topics"]
    assert isinstance(nodes, list)
    assert len(nodes) == 11  # nine topics, a fork and a milestone
    assert [n["slug"] for n in nodes][:3] == ["html", "javascript", "git"]
    assert nodes[0]["comes_after"] == []
    assert nodes[1]["comes_after"][0]["slug"] == "html"
    assert set(nodes[0]) == {
        "slug",
        "kind",
        "title",
        "comes_after",
        "levels_available",
        "map_x",
        "map_y",
        "from_depth",
        "positions",
    }


def _clear_resources(db: Session, slug: str) -> list[int]:
    """Delete the path's resources; return the ids of its topic levels."""
    level_ids = list(
        db.scalars(
            select(TopicLevel.id)
            .join(Topic, Topic.id == TopicLevel.topic_id)
            .join(Path, Path.id == Topic.path_id)
            .where(Path.slug == slug, Topic.kind == "topic")
            .order_by(TopicLevel.id)
        )
    )
    db.execute(delete(Resource).where(Resource.level_id.in_(level_ids)))
    db.flush()
    return level_ids


def _add_resource(db: Session, level_id: int, position: int, filled: int) -> None:
    """A project resource with its first `filled` details (about, step, notes, done-when, link)."""
    resource = Resource(level_id=level_id, position=position, kind="project")
    resource.title_ar, resource.title_en = "مشروع", "Project"
    if filled >= 1:
        resource.about_ar, resource.about_en = "عن", "About"
    if filled >= 3:
        resource.tip_ar, resource.tip_en = "نصيحة", "Tip"
    if filled >= 4:
        resource.done_when_ar, resource.done_when_en = "انتهى", "Done"
    db.add(resource)
    db.flush()
    if filled >= 2:
        db.add(ResourceStep(resource_id=resource.id, position=1, text_ar="خطوة", text_en="Step"))
    if filled >= 5:
        db.add(
            ResourceLink(
                resource_id=resource.id,
                position=1,
                label_ar="رابط",
                label_en="Link",
                url="https://example.com/a",
            )
        )
    db.flush()


@pytest.mark.parametrize(
    ("filled", "percent", "missing"), [(0, 0, 1), (3, 0, 1), (4, 100, 0), (5, 100, 0)]
)
def test_a_resource_is_complete_from_four_of_five_details(
    sign_in: Callable[[str | None], TestClient],
    db_session: Session,
    filled: int,
    percent: int,
    missing: int,
) -> None:
    levels = _clear_resources(db_session, WEB)
    _add_resource(db_session, levels[0], 1, filled)
    body = _editor(sign_in("layla"))
    stats = body["stats"]
    assert isinstance(stats, dict)
    assert (stats["resources"], stats["resources_missing_details"]) == (1, missing)
    assert body["readiness_percent"] == percent


def test_a_one_language_detail_does_not_count(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    levels = _clear_resources(db_session, WEB)
    _add_resource(db_session, levels[0], 1, 4)
    db_session.execute(
        update(Resource).where(Resource.level_id == levels[0]).values(done_when_en=None)
    )
    stats = _editor(sign_in("layla"))["stats"]
    assert isinstance(stats, dict)
    assert stats["resources_missing_details"] == 1


def test_a_path_with_no_resources_is_zero_percent(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    _clear_resources(db_session, WEB)
    body = _editor(sign_in("layla"))
    assert body["readiness_percent"] == 0
    assert body["stats"] == {
        "topics": 9,
        "resources": 0,
        "unavailable_levels": 9,
        "resources_missing_details": 0,
    }


def test_one_of_three_resources_complete_rounds_to_33(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    levels = _clear_resources(db_session, WEB)
    for position, filled in enumerate((5, 1, 2), start=1):
        _add_resource(db_session, levels[0], position, filled)
    assert _editor(sign_in("layla"))["readiness_percent"] == 33


def _statements_for(db: Session, call: Callable[[], object]) -> int:
    """How many SQL statements `call` runs on the test connection."""
    seen: list[object] = []

    def record(*args: object) -> None:
        seen.append(args[2])

    bind = db.get_bind()
    event.listen(bind, "before_cursor_execute", record)
    try:
        call()
    finally:
        event.remove(bind, "before_cursor_execute", record)
    return len(seen)


def test_the_overview_costs_the_same_statements_for_few_and_many_topics(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla, sara = sign_in("layla"), sign_in("sara")
    many = _statements_for(db_session, lambda: _editor(layla, WEB))  # 11 nodes, 37 resources
    few = _statements_for(db_session, lambda: _editor(sara, DATA))  # 7 nodes, 24 resources
    assert many == few


# --- publish ----------------------------------------------------------------------------


def test_publishing_stamps_the_review_date_and_clears_the_chip(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    response = layla.post(f"/api/owner/paths/{WEB}/publish")
    assert response.status_code == 200
    assert response.json() == {"last_published_on": FROZEN_DAY, "has_unpublished_changes": False}
    body = _editor(layla)
    assert body["has_unpublished_changes"] is False
    assert body["last_published_on"] == FROZEN_DAY
    row = db_session.scalars(
        select(PathProfile).where(PathProfile.path_id == _path_id(db_session, WEB))
    ).one()
    assert row.published_at is not None
    assert row.last_reviewed_on is not None and row.last_reviewed_on.isoformat() == FROZEN_DAY


def test_publishing_twice_changes_nothing_more(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    first = layla.post(f"/api/owner/paths/{WEB}/publish")
    second = layla.post(f"/api/owner/paths/{WEB}/publish")
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()


def test_any_write_after_a_publish_flips_the_chip_back(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    layla.post(f"/api/owner/paths/{WEB}/publish")
    link = {"kind": "link", "label": {"ar": "ر", "en": "L"}, "url": "https://example.com/"}
    assert layla.put(f"/api/owner/paths/{WEB}/links", json={"links": [link]}).status_code == 200
    assert _editor(layla)["has_unpublished_changes"] is True
    layla.post(f"/api/owner/paths/{WEB}/publish")
    assert _editor(layla)["has_unpublished_changes"] is False


def test_the_visitor_map_shows_the_new_review_date(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    sign_in("layla").post(f"/api/owner/paths/{WEB}/publish")
    visitor = sign_in(None).get(f"/api/paths/{WEB}/map")
    assert visitor.status_code == 200
    assert visitor.json()["last_reviewed_on"] == FROZEN_DAY


def test_a_path_that_is_not_live_cannot_be_published(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    db_session.execute(update(Path).where(Path.slug == WEB).values(status="coming_soon"))
    response = sign_in("layla").post(f"/api/owner/paths/{WEB}/publish")
    assert response.status_code == 409
    assert response.json()["code"] == "path_not_live"
    assert _editor(sign_in("layla"))["status"] == "coming_soon"


def test_publishing_leaves_other_paths_alone(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    sign_in("layla").post(f"/api/owner/paths/{WEB}/publish")
    assert _editor(sign_in("sara"), DATA)["has_unpublished_changes"] is True
