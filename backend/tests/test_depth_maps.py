"""Depth maps: a topic may appear from a deeper depth and be drawn elsewhere per depth.

Every test builds its own path `depth-test`: a -> b -> c -> d, where b appears from depth 2 and
d from depth 3. The seeded sample paths are untouched and must behave as before.
"""

import itertools
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmap_map.depth_trail import bypass_hidden
from app.roadmap_map.models import TopicDepthPosition, TopicLevel, TopicLink, TopicProfile
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.seo_support import read_page
from tests.test_roadmaps import _insert_path

pytest_plugins = ["tests.seo_fixtures"]  # fixture: seo_client

SLUG = "depth-test"
MAP = f"/api/paths/{SLUG}/map"
EDITOR = f"/api/owner/paths/{SLUG}"
ME = f"/api/me/paths/{SLUG}"
FROM_DEPTH = {"a": 1, "b": 2, "c": 1, "d": 3}
ARABIC = {"a": "أول", "b": "ثان", "c": "ثالث", "d": "رابع"}
_emails = itertools.count(1)


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Sign-in and sign-up throttle counters commit on their own connection."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))
    yield
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


@pytest.fixture
def path(db_session: Session) -> Path:
    """A live path with a chain a -> b -> c -> d, three levels each, base positions on a and c."""
    created = _insert_path(db_session, slug=SLUG)
    previous: Topic | None = None
    for step, (slug, from_depth) in enumerate(FROM_DEPTH.items(), start=1):
        topic = Topic(
            path_id=created.id,
            slug=slug,
            kind="topic",
            title_ar=ARABIC[slug],
            title_en=slug.upper(),
            short_title_ar="م",
            short_title_en=slug.upper(),
            step=step,
            step_position=1,
            from_depth=from_depth,
        )
        db_session.add(topic)
        db_session.flush()
        for depth in (1, 2, 3):
            db_session.add(
                TopicLevel(topic_id=topic.id, depth=depth, summary_ar="م", summary_en="S", hours=1)
            )
        if previous is not None:
            db_session.add(TopicLink(topic_id=topic.id, after_topic_id=previous.id))
        if slug in ("a", "c"):
            db_session.add(TopicProfile(topic_id=topic.id, map_x=step * 100, map_y=300))
        previous = topic
    db_session.flush()
    return created


def _map(client: TestClient, depth: str | None = None) -> dict[str, Any]:
    response = client.get(MAP, params={} if depth is None else {"depth": depth})
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _trail(body: dict[str, Any]) -> dict[str, list[str]]:
    return {node["slug"]: node["comes_after"] for node in body["nodes"]}


def _owner(app_factory: AppFactory, who: str | None) -> TestClient:
    client = with_csrf(client_for(app_factory()))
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


def _student(app_factory: AppFactory) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {
        "display_name": "Student",
        "email": f"depth-{next(_emails)}@example.test",
        "password": "correct horse battery",
    }
    assert browser.post("/api/auth/sign-up", json=body).status_code == 201
    return browser


def _set_target(student: TestClient, depth: str) -> None:
    assert student.put(f"{ME}/target", json={"depth": depth}).status_code == 200


def _complete(student: TestClient, topic: str, depth: str = "essentials") -> dict[str, Any]:
    response = student.put(f"{ME}/topics/{topic}/levels/{depth}")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _progress(student: TestClient) -> dict[str, Any]:
    body: dict[str, Any] = student.get(f"{ME}/progress").json()
    return body


def _states(body: dict[str, Any]) -> dict[str, str]:
    return {node["slug"]: node["state"] for node in body["nodes"]}


# --- the pure trail rule -------------------------------------------------------------------


def test_hidden_nodes_are_bypassed_through_a_chain_and_a_fork_of_parents() -> None:
    order = ["a", "b", "c", "d", "e"]
    stored = {"b": ["a"], "c": ["b"], "d": ["a", "c"], "e": ["d"]}
    assert bypass_hidden(order, stored, {"b", "c"}) == {"a": (), "d": ("a",), "e": ("d",)}
    assert bypass_hidden(order, stored, set())["d"] == ("a", "c")


# --- the map API ---------------------------------------------------------------------------


def test_without_a_depth_every_topic_comes_back_with_the_stored_trail(
    client: TestClient, path: Path
) -> None:
    body = _map(client)
    assert [n["slug"] for n in body["nodes"]] == ["a", "b", "c", "d"]
    assert _trail(body) == {"a": [], "b": ["a"], "c": ["b"], "d": ["c"]}
    assert [n["from_depth"] for n in body["nodes"]] == [1, 2, 1, 3]
    assert all(n["positions"] == [] for n in body["nodes"])
    assert body["topic_count"] == 4


def test_a_depth_hides_later_topics_and_joins_the_trail_across_them(
    client: TestClient, path: Path
) -> None:
    essentials = _map(client, "essentials")
    assert _trail(essentials) == {"a": [], "c": ["a"]}
    assert essentials["topic_count"] == 2
    practitioner = _map(client, "practitioner")
    assert _trail(practitioner) == {"a": [], "b": ["a"], "c": ["b"]}
    assert _trail(_map(client, "mastery")) == {"a": [], "b": ["a"], "c": ["b"], "d": ["c"]}


def test_a_bad_depth_is_a_validation_error(client: TestClient, path: Path) -> None:
    response = client.get(MAP, params={"depth": "expert"})
    assert response.status_code == 422
    assert set(response.json()) == {"code", "message", "fields"}


def test_a_seeded_path_has_no_differences(client: TestClient) -> None:
    plain = client.get("/api/paths/web-development/map").json()
    for depth in ("essentials", "practitioner", "mastery"):
        at = client.get("/api/paths/web-development/map", params={"depth": depth}).json()
        assert at["nodes"] == plain["nodes"]
    assert {n["from_depth"] for n in plain["nodes"]} == {1}
    assert all(n["positions"] == [] for n in plain["nodes"])


# --- per-depth positions through the editor ------------------------------------------------


def test_an_owner_draws_a_topic_elsewhere_at_one_depth_and_resets_it(
    app_factory: AppFactory, client: TestClient, path: Path
) -> None:
    layla = _owner(app_factory, "layla")
    put = layla.put(f"{EDITOR}/topics/c/positions/2", json={"map_x": 640, "map_y": 90})
    assert put.status_code == 200, put.text
    assert put.json()["positions"] == [{"depth": 2, "map_x": 640, "map_y": 90}]
    node = {n["slug"]: n for n in _map(client)["nodes"]}["c"]
    assert (node["map_x"], node["map_y"]) == (300, 300)  # no depth: the base position
    assert node["positions"] == [{"depth": 2, "map_x": 640, "map_y": 90}]
    at_two = {n["slug"]: n for n in _map(client, "practitioner")["nodes"]}["c"]
    assert (at_two["map_x"], at_two["map_y"]) == (640, 90)
    at_one = {n["slug"]: n for n in _map(client, "essentials")["nodes"]}["c"]
    assert (at_one["map_x"], at_one["map_y"]) == (300, 300)  # other depths keep the base
    again = layla.put(f"{EDITOR}/topics/c/positions/2", json={"map_x": 10, "map_y": 20})
    assert again.json()["positions"] == [{"depth": 2, "map_x": 10, "map_y": 20}]
    reset = layla.delete(f"{EDITOR}/topics/c/positions/2")
    assert (reset.status_code, reset.json()["positions"]) == (200, [])
    assert layla.delete(f"{EDITOR}/topics/c/positions/2").status_code == 200  # idempotent


@pytest.mark.parametrize(
    ("depth", "body"),
    [
        (0, {"map_x": 1, "map_y": 1}),
        (4, {"map_x": 1, "map_y": 1}),
        (1, {"map_x": -1, "map_y": 1}),
        (1, {"map_x": 1, "map_y": 2001}),
        (1, {"map_x": 1}),
    ],
)
def test_a_position_outside_the_range_is_refused(
    app_factory: AppFactory, path: Path, depth: int, body: dict[str, int]
) -> None:
    response = _owner(app_factory, "layla").put(f"{EDITOR}/topics/c/positions/{depth}", json=body)
    assert response.status_code == 422


def test_position_routes_refuse_signed_out_students_and_other_owners(
    app_factory: AppFactory, path: Path
) -> None:
    url = f"{EDITOR}/topics/c/positions/1"
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        client = _owner(app_factory, who)
        assert client.put(url, json={"map_x": 1, "map_y": 1}).status_code == status, who
        assert client.delete(url).status_code == status, who


def test_an_unknown_topic_is_a_404_and_the_database_refuses_bad_positions(
    app_factory: AppFactory, db_session: Session, path: Path
) -> None:
    layla = _owner(app_factory, "layla")
    assert (
        layla.put(f"{EDITOR}/topics/zzz/positions/1", json={"map_x": 1, "map_y": 1}).status_code
        == 404
    )
    topic_id = db_session.scalars(select(Topic.id).where(Topic.path_id == path.id)).first()
    assert topic_id is not None
    for depth, x in ((0, 1), (4, 1), (1, 2001)):
        with pytest.raises(IntegrityError), db_session.begin_nested():
            db_session.add(TopicDepthPosition(topic_id=topic_id, depth=depth, map_x=x, map_y=1))
            db_session.flush()


# --- "appears from" through the editor -----------------------------------------------------


def test_an_owner_sets_and_clears_where_a_topic_appears_from(
    app_factory: AppFactory, client: TestClient, path: Path
) -> None:
    layla = _owner(app_factory, "layla")
    response = layla.patch(f"{EDITOR}/topics/a", json={"from_depth": 3})
    assert response.status_code == 200, response.text
    nodes = {n["slug"]: n["from_depth"] for n in response.json()["topics"]}
    assert nodes["a"] == 3
    assert layla.get(f"{EDITOR}/editor").json()["topics"][0]["from_depth"] == 3
    assert [n["slug"] for n in _map(client, "essentials")["nodes"]] == ["c"]
    layla.patch(f"{EDITOR}/topics/a", json={"from_depth": 1})
    assert _trail(_map(client, "essentials")) == {"a": [], "c": ["a"]}


@pytest.mark.parametrize("body", [{"from_depth": 0}, {"from_depth": 4}, {"from_depth": None}])
def test_a_bad_from_depth_is_refused(app_factory: AppFactory, path: Path, body: Any) -> None:
    response = _owner(app_factory, "layla").patch(f"{EDITOR}/topics/a", json=body)
    assert response.status_code == 422


def test_only_a_topic_may_appear_from_a_deeper_depth(app_factory: AppFactory, path: Path) -> None:
    layla = _owner(app_factory, "layla")
    fork = layla.post(
        f"{EDITOR}/topics",
        json={"kind": "milestone", "title": {"ar": "م", "en": "Done"}, "comes_after": "d"},
    )
    assert fork.status_code == 201, fork.text
    response = layla.patch(f"{EDITOR}/topics/{fork.json()['slug']}", json={"from_depth": 2})
    assert (response.status_code, response.json()["code"]) == (422, "from_depth_topics_only")


def test_editing_from_depth_needs_the_owner(app_factory: AppFactory, path: Path) -> None:
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        response = _owner(app_factory, who).patch(f"{EDITOR}/topics/a", json={"from_depth": 2})
        assert response.status_code == status, who


# --- progress, unlocking and percent -------------------------------------------------------


def test_a_hidden_topic_is_not_counted_and_does_not_block_the_next_one(
    app_factory: AppFactory, path: Path
) -> None:
    student = _student(app_factory)
    body = _progress(student)  # essentials by default: a and c count, b and d are hidden
    assert {n["slug"]: (n["hidden"], n["counted"]) for n in body["nodes"]} == {
        "a": (False, True),
        "b": (True, False),
        "c": (False, True),
        "d": (True, False),
    }
    assert body["next"] == {"slug": "a", "depth": "essentials"}
    assert _states(body)["c"] == "locked"
    body = _complete(student, "a")
    assert (_states(body)["c"], body["percent"]) == ("available", 50)  # b does not block c
    assert body["next"] == {"slug": "c", "depth": "essentials"}
    assert _complete(student, "c")["percent"] == 100


def test_the_target_counts_levels_up_to_it_over_the_visible_topics(
    app_factory: AppFactory, path: Path
) -> None:
    student = _student(app_factory)
    _set_target(student, "practitioner")
    body = _progress(student)  # a, b, c visible, two levels each
    assert [n["slug"] for n in body["nodes"] if n["hidden"]] == ["d"]
    assert body["percent"] == 0
    _complete(student, "a")
    body = _complete(student, "a", "practitioner")
    assert body["percent"] == 33  # 2 of 6 levels
    assert _states(body)["b"] == "available"
    assert _states(body)["c"] == "locked"  # c now follows b


def test_raising_the_target_adds_new_topics_as_not_done_and_recomputes_the_percent(
    app_factory: AppFactory, path: Path
) -> None:
    student = _student(app_factory)
    _complete(student, "a")
    _complete(student, "c")
    assert _progress(student)["percent"] == 100
    _set_target(student, "practitioner")
    body = _progress(student)
    states = _states(body)
    assert body["percent"] == 33  # a and c Essentials of 6 levels
    assert states["b"] == "done" or states["b"] == "available"
    assert states["b"] == "available"  # newly visible, its predecessor a is done
    assert states["c"] == "done"  # completed work is kept even though it now follows b
    assert body["next"] == {"slug": "a", "depth": "practitioner"}


def test_completed_work_on_a_topic_that_hides_is_kept_but_stops_counting(
    app_factory: AppFactory, path: Path
) -> None:
    student = _student(app_factory)
    _set_target(student, "practitioner")
    _complete(student, "a")
    body = _complete(student, "b")
    assert body["percent"] == 33
    _set_target(student, "essentials")
    body = _progress(student)
    nodes = {n["slug"]: n for n in body["nodes"]}
    assert nodes["b"]["hidden"] is True and nodes["b"]["counted"] is False
    assert nodes["b"]["completed_depths"] == ["essentials"]  # kept
    assert nodes["b"]["state"] == "done"
    assert body["percent"] == 50  # a of {a, c}
    _set_target(student, "practitioner")
    assert _states(_progress(student))["b"] == "done"


def test_a_level_of_a_hidden_topic_cannot_be_completed(app_factory: AppFactory, path: Path) -> None:
    student = _student(app_factory)
    response = student.put(f"{ME}/topics/b/levels/essentials")
    assert (response.status_code, response.json()["code"]) == (409, "topic_not_at_depth")
    assert student.delete(f"{ME}/topics/b/levels/essentials").status_code == 409


def test_the_dashboard_share_card_and_owner_view_use_the_same_percent(
    app_factory: AppFactory, path: Path
) -> None:
    student = _student(app_factory)
    _set_target(student, "essentials")
    _complete(student, "a")
    assert _progress(student)["percent"] == 50
    focus = student.get("/api/me/dashboard").json()["focus"]
    assert (focus["path"]["slug"], focus["percent"]) == (SLUG, 50)
    _complete(student, "c")
    share = student.get(f"{ME}/share").json()
    assert (share["percent"], share["reached_depth"]) == (100, "essentials")
    rows = _owner(app_factory, "layla").get(f"{EDITOR}/students").json()["items"]
    assert [(row["target_depth"], row["percent"]) for row in rows] == [(1, 100)]


# --- public pages --------------------------------------------------------------------------


def test_the_path_page_lists_the_default_depth_topics_but_every_topic_has_a_page(
    seo_client: TestClient, path: Path
) -> None:
    listed = read_page(seo_client.get(f"/api/seo/page/roadmaps/{SLUG}").text).list_items
    assert [item.split(" - ")[0] for item in listed[-2:]] == [ARABIC["a"], ARABIC["c"]]
    assert ARABIC["b"] not in listed[-2:]
    assert seo_client.get(f"/api/seo/page/roadmaps/{SLUG}/b").status_code == 200


def test_a_topic_page_of_the_api_exists_whatever_its_depth(client: TestClient, path: Path) -> None:
    assert client.get(f"/api/paths/{SLUG}/topics/d").status_code == 200
