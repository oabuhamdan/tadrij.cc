"""Owner API for the topic map (feature topic-map): create, rename, move, delete and the layout."""

from collections.abc import Callable
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.live.models import LiveSession
from app.my_roadmap.models import ForkChoice, LevelCompletion
from app.roadmap_map.models import TopicLink, TopicProfile
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"
DATA = "data-analysis"
BASE = f"/api/owner/paths/{WEB}/topics"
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


def _title(en: str = "New topic", ar: str = "موضوع جديد") -> dict[str, str]:
    return {"ar": ar, "en": en}


def _create(
    client: TestClient, kind: str = "topic", after: str | None = "git", en: str = "New topic"
) -> Any:
    return client.post(BASE, json={"kind": kind, "title": _title(en), "comes_after": after})


def _nodes(client: TestClient) -> dict[str, dict[str, Any]]:
    body = client.get(f"/api/owner/paths/{WEB}/editor").json()
    return {node["slug"]: node for node in body["topics"]}


def _slots(db: Session, slug: str = WEB) -> dict[str, tuple[int, int]]:
    rows = db.execute(
        select(Topic.slug, Topic.step, Topic.step_position)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == slug)
    )
    return {row.slug: (row.step, row.step_position) for row in rows}


def _topic_id(db: Session, slug: str) -> int:
    return db.scalars(
        select(Topic.id)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == WEB, Topic.slug == slug)
    ).one()


def _assert_layout_is_consistent(db: Session) -> None:
    """Every node's step follows its parents and no two nodes share a slot."""
    slots = _slots(db)
    assert len(set(slots.values())) == len(slots)
    kinds = dict(
        db.execute(select(Topic.slug, Topic.kind).join(Path).where(Path.slug == WEB)).all()
    )
    parent = Topic.__table__.alias("p")
    links = db.execute(
        select(Topic.slug, parent.c.slug)
        .select_from(TopicLink)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .join(parent, parent.c.id == TopicLink.after_topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == WEB)
    ).all()
    parents: dict[str, list[str]] = {}
    for child, after in links:
        parents.setdefault(child, []).append(after)
    for slug, (step, position) in slots.items():
        highest = max((slots[p][0] for p in parents.get(slug, [])), default=0)
        special = kinds[slug] != "topic"
        assert step == (max(highest, 1) if special else highest + 1), slug
        assert (position == 20) == special, slug


# --- access on every route --------------------------------------------------------------

ROUTES = (
    ("post", BASE, {"kind": "topic", "title": _title(), "comes_after": "git"}),
    ("patch", f"{BASE}/react", {"title": _title("React!")}),
    ("delete", f"{BASE}/milestone", None),
)


def _send(client: TestClient, method: str, url: str, body: Any) -> Any:
    return getattr(client, method)(url, **({"json": body} if body is not None else {}))


@pytest.mark.parametrize(("method", "url", "body"), ROUTES)
def test_a_route_refuses_signed_out_students_and_other_owners(
    sign_in: Callable[[str | None], TestClient], method: str, url: str, body: Any
) -> None:
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        response = _send(sign_in(who), method, url, body)
        assert response.status_code == status, who
        assert set(response.json()) == ERROR_KEYS


@pytest.mark.parametrize("who", ["layla", "muna"])
@pytest.mark.parametrize(("method", "url", "body"), ROUTES)
def test_the_owner_and_an_admin_get_in(
    sign_in: Callable[[str | None], TestClient], who: str, method: str, url: str, body: Any
) -> None:
    assert _send(sign_in(who), method, url, body).status_code in {200, 201, 204}


def test_a_write_without_a_csrf_token_is_refused(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    client.post(
        "/api/auth/sign-in",
        json={"email": "layla@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert client.post(BASE, json={"kind": "topic", "title": _title()}).status_code == 403
    assert client.patch(f"{BASE}/react", json={"title": _title()}).status_code == 403
    assert client.delete(f"{BASE}/milestone").status_code == 403


def test_a_topic_of_another_path_is_not_reachable(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    assert _create(layla, after="excel").status_code == 404
    assert layla.patch(f"{BASE}/excel", json={"title": _title()}).status_code == 404
    assert layla.delete(f"{BASE}/excel").status_code == 404
    assert (
        layla.patch(f"{BASE}/react", json={"comes_after": "excel"}).json()["code"]
        == "topic_not_found"
    )
    assert layla.delete(f"{BASE}/{'x' * 65}").status_code == 422


# --- create -----------------------------------------------------------------------------


def test_a_topic_takes_the_step_after_its_parent_and_the_lowest_free_slot(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = _slots(db_session)
    response = _create(layla, en="Web Accessibility")
    assert response.status_code == 201
    body = response.json()
    assert body["slug"] == "web-accessibility"
    assert body["kind"] == "topic"
    assert body["comes_after"][0]["slug"] == "git"
    assert body["levels_available"] == 0
    slots = _slots(db_session)
    git_step = before["git"][0]
    taken = {slot for step, slot in before.values() if step == git_step + 1}
    assert slots["web-accessibility"] == (git_step + 1, min(set(range(1, 20)) - taken))
    assert {k: v for k, v in slots.items() if k != "web-accessibility"} == before
    _assert_layout_is_consistent(db_session)


def test_coordinates_come_from_the_parent_and_existing_nodes_never_move(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    before = _nodes(layla)
    # git is drawn at (510, 90): the new node is 200 to the side, free of the fork at (730, 345).
    first = _create(layla).json()
    assert (first["map_x"], first["map_y"]) == (710, 90)
    second = _create(layla, en="Another").json()
    assert (second["map_x"], second["map_y"]) == (710, 190)
    after = _nodes(layla)
    assert {k: (v["map_x"], v["map_y"]) for k, v in before.items()} == {
        k: (after[k]["map_x"], after[k]["map_y"]) for k in before
    }


def test_a_parent_without_coordinates_gives_a_node_without_coordinates(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    topic_id = _topic_id(db_session, "git")
    db_session.execute(delete(TopicProfile).where(TopicProfile.topic_id == topic_id))
    created = _create(sign_in("layla")).json()
    assert (created["map_x"], created["map_y"]) == (None, None)


def test_the_y_position_is_clamped_to_the_map_edge(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    topic_id = _topic_id(db_session, "git")
    db_session.execute(
        update(TopicProfile).where(TopicProfile.topic_id == topic_id).values(map_y=1990, map_x=1900)
    )
    created = _create(sign_in("layla")).json()
    assert (created["map_x"], created["map_y"]) == (2000, 1990)


def test_a_fork_and_a_milestone_close_their_parents_step_from_slot_20(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = _slots(db_session)
    fork = _create(layla, "fork", "projects", "Pick one").json()
    assert fork["slug"] == "pick-one"
    assert _slots(db_session)["pick-one"] == (before["projects"][0], 20)
    milestone = _create(layla, "milestone", "node", "Done").json()
    assert milestone["kind"] == "milestone"
    assert _slots(db_session)["done"] == (before["node"][0], 20)
    _assert_layout_is_consistent(db_session)


def test_a_fork_or_milestone_must_come_after_a_topic(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    for kind in ("fork", "milestone"):
        response = _create(layla, kind, "fork", "Again")
        assert response.status_code == 422
        assert response.json()["code"] == "parent_must_be_topic"


def test_a_second_special_node_on_one_step_is_step_full(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    assert _create(layla, "fork", "react", "First").status_code == 201
    second = _create(layla, "milestone", "react", "Second")
    assert (second.status_code, second.json()["code"]) == (422, "step_full")


def test_nodes_other_than_the_first_topic_need_a_parent(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    for kind in ("topic", "fork", "milestone"):
        response = _create(layla, kind, None)
        assert (response.status_code, response.json()["code"]) == (422, "needs_parent")


def test_the_first_node_of_an_empty_path_is_a_topic_without_parent(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    db_session.execute(update(LiveSession).values(topic_id=None, level=None))
    web = select(Path.id).where(Path.slug == WEB).scalar_subquery()
    db_session.execute(delete(Topic).where(Topic.path_id == web))
    layla = sign_in("layla")
    assert _create(layla, "fork", None).json()["code"] == "needs_parent"
    first = _create(layla, "topic", None, "Start")
    assert first.status_code == 201
    assert _slots(db_session) == {"start": (1, 1)}
    assert _create(layla, "topic", None, "Two").json()["code"] == "needs_parent"


def test_a_path_has_at_most_60_nodes(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    parent = "milestone"
    for index in range(60 - len(_nodes(layla))):
        parent = _create(layla, "topic", parent, f"Node {index}").json()["slug"]
    assert len(_nodes(layla)) == 60
    over = _create(layla, "topic", parent, "One too many")
    assert (over.status_code, over.json()["code"]) == (422, "too_many_topics")


def test_a_step_holds_19_topics_and_the_20th_is_step_full(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    on_step = sum(1 for step, slot in _slots(db_session).values() if step == 4 and slot != 20)
    for index in range(19 - on_step):
        assert _create(layla, "topic", "git", f"Side {index}").status_code == 201
    full = _create(layla, "topic", "git", "Too many")
    assert (full.status_code, full.json()["code"]) == (422, "step_full")
    assert sorted(slot for step, slot in _slots(db_session).values() if step == 4) == list(
        range(1, 20)
    )


def test_slugs_are_unique_within_the_path(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    slugs = [_create(layla, en="Same name").json()["slug"] for _ in range(3)]
    assert slugs == ["same-name", "same-name-2", "same-name-3"]
    assert _create(layla, en="***").json()["slug"] == "topic"
    assert _create(layla, "fork", "react", "!!").json()["slug"] == "fork-2"
    other = sign_in("sara").post(
        f"/api/owner/paths/{DATA}/topics",
        json={"kind": "topic", "title": _title("Same name"), "comes_after": "excel"},
    )
    assert other.json()["slug"] == "same-name"


@pytest.mark.parametrize(("length", "status"), [(120, 201), (121, 422)])
def test_title_length_boundaries(
    sign_in: Callable[[str | None], TestClient], length: int, status: int
) -> None:
    response = _create(sign_in("layla"), en="x" * length)
    assert response.status_code == status
    if status == 422:
        assert response.json()["code"] == "validation_error"
        assert "title.en" in response.json()["fields"]


def test_a_long_title_gets_a_short_title_cut_on_a_word(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    title = " ".join(["word"] * 20)
    created = _create(sign_in("layla"), en=title).json()
    short = db_session.scalars(
        select(Topic.short_title_en).where(Topic.slug == created["slug"])
    ).one()
    assert short == " ".join(["word"] * 12)
    assert len(created["slug"]) <= 64


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "topic", "title": {"ar": "  ", "en": "x"}, "comes_after": "git"},
        {"kind": "topic", "title": {"ar": "س", "en": "bad\x00"}, "comes_after": "git"},
        {"kind": "topic", "title": {"ar": "س"}, "comes_after": "git"},
        {"kind": "course", "title": {"ar": "س", "en": "x"}, "comes_after": "git"},
        {"kind": "topic", "title": {"ar": "س", "en": "x"}, "comes_after": "g" * 65},
        {"kind": "topic", "title": {"ar": "س", "en": "x"}, "comes_after": "git", "extra": 1},
    ],
)
def test_bad_bodies_are_validation_errors(
    sign_in: Callable[[str | None], TestClient], body: dict[str, Any]
) -> None:
    response = sign_in("layla").post(BASE, json=body)
    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS


# --- move -------------------------------------------------------------------------------


def test_moving_a_node_renumbers_its_whole_subtree_in_one_transaction(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    # git comes after javascript; after html directly it moves up a step and its subtree follows,
    # so rows step into slots other rows still hold until the transaction ends.
    response = layla.patch(f"{BASE}/git", json={"comes_after": "html"})
    assert response.status_code == 200
    slots = _slots(db_session)
    assert slots["git"][0] == 2
    assert slots["react"][0] == 3
    assert slots["fork"] == (2, 20)
    _assert_layout_is_consistent(db_session)
    assert response.json()["topics"][0]["slug"] == "html"
    moved = next(n for n in response.json()["topics"] if n["slug"] == "git")
    assert [p["slug"] for p in moved["comes_after"]] == ["html"]


def test_moving_a_node_down_pushes_its_subtree_down(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = _slots(db_session)
    assert layla.patch(f"{BASE}/react", json={"comes_after": "databases"}).status_code == 200
    slots = _slots(db_session)
    assert slots["react"][0] == before["databases"][0] + 1
    assert slots["projects"][0] == slots["react"][0] + 1
    assert slots["deployment"][0] == slots["react"][0] + 2
    _assert_layout_is_consistent(db_session)


def test_a_seeded_node_with_several_parents_gets_exactly_the_one_sent(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = _nodes(layla)["milestone"]["comes_after"]
    assert sorted(p["slug"] for p in before) == ["apis", "deployment"]
    response = layla.patch(f"{BASE}/milestone", json={"comes_after": "projects"})
    assert response.status_code == 200
    moved = next(n for n in response.json()["topics"] if n["slug"] == "milestone")
    assert [p["slug"] for p in moved["comes_after"]] == ["projects"]
    assert _slots(db_session)["milestone"] == (_slots(db_session)["projects"][0], 20)
    _assert_layout_is_consistent(db_session)


def test_a_cycle_is_refused_and_changes_nothing(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = _slots(db_session)
    for slug, parent in (("html", "react"), ("react", "react"), ("git", "milestone")):
        response = layla.patch(f"{BASE}/{slug}", json={"comes_after": parent})
        assert response.status_code == 422, slug
        assert response.json()["code"] in {"would_cycle", "parent_must_be_topic"}
    assert (
        layla.patch(f"{BASE}/html", json={"comes_after": "react"}).json()["code"] == "would_cycle"
    )
    assert (
        layla.patch(f"{BASE}/react", json={"comes_after": "react"}).json()["code"] == "would_cycle"
    )
    assert (
        layla.patch(f"{BASE}/git", json={"comes_after": "milestone"}).json()["code"]
        == "would_cycle"
    )
    assert _slots(db_session) == before


def test_a_fork_or_milestone_cannot_be_moved_under_a_fork(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    response = sign_in("layla").patch(f"{BASE}/milestone", json={"comes_after": "fork"})
    assert (response.status_code, response.json()["code"]) == (422, "parent_must_be_topic")


def test_only_one_first_topic_and_never_a_first_fork(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    other_topic = layla.patch(f"{BASE}/javascript", json={"comes_after": None})
    assert (other_topic.status_code, other_topic.json()["code"]) == (422, "needs_parent")
    special = layla.patch(f"{BASE}/fork", json={"comes_after": None})
    assert (special.status_code, special.json()["code"]) == (422, "needs_parent")
    same = layla.patch(f"{BASE}/html", json={"comes_after": None})
    assert same.status_code == 200


def test_a_first_topic_can_be_set_when_there_is_no_other(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    """Removing the old first topic's link makes room: a topic with no parent becomes step 1."""
    db_session.execute(update(LiveSession).values(topic_id=None, level=None))
    db_session.execute(delete(Topic).where(Topic.id == _topic_id(db_session, "html")))
    layla = sign_in("layla")
    assert layla.patch(f"{BASE}/javascript", json={"comes_after": None}).status_code == 200
    assert _slots(db_session)["javascript"][0] == 1


def test_a_move_that_overfills_a_step_is_step_full_and_changes_nothing(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    for index in range(17):
        assert _create(layla, "topic", "git", f"Side {index}").status_code == 201
    before = _slots(db_session)
    response = layla.patch(f"{BASE}/databases", json={"comes_after": "git"})
    assert (response.status_code, response.json()["code"]) == (422, "step_full")
    assert _slots(db_session) == before


def test_a_rename_keeps_the_slug_and_the_map(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = _slots(db_session)
    response = layla.patch(f"{BASE}/react", json={"title": _title("Frontend UI", "واجهات")})
    assert response.status_code == 200
    node = next(n for n in response.json()["topics"] if n["slug"] == "react")
    assert node["title"] == _title("Frontend UI", "واجهات")
    assert _slots(db_session) == before
    again = _create(layla, en="Frontend UI").json()["slug"]
    assert again == "frontend-ui"


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"title": None},
        {"title": {"ar": "س", "en": ""}},
        {"title": {"ar": "س"}},
        {"title": {"ar": "س", "en": "x"}, "extra": True},
    ],
)
def test_a_bad_patch_body_is_refused(
    sign_in: Callable[[str | None], TestClient], body: dict[str, Any]
) -> None:
    response = sign_in("layla").patch(f"{BASE}/react", json=body)
    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS


# --- delete -----------------------------------------------------------------------------


def test_a_topic_others_come_after_cannot_be_deleted(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    response = sign_in("layla").delete(f"{BASE}/html")
    assert (response.status_code, response.json()["code"]) == (409, "topic_has_followers")


def test_a_deleted_node_leaves_the_editor_and_the_visitor_map(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    visitor = sign_in(None)
    assert any(
        n["slug"] == "milestone" for n in visitor.get(f"/api/paths/{WEB}/map").json()["nodes"]
    )
    assert layla.delete(f"{BASE}/milestone").status_code == 204
    assert "milestone" not in _nodes(layla)
    assert not any(
        n["slug"] == "milestone" for n in visitor.get(f"/api/paths/{WEB}/map").json()["nodes"]
    )
    assert layla.delete(f"{BASE}/apis").status_code == 204  # nothing comes after it any more
    assert layla.delete(f"{BASE}/milestone").status_code == 404
    _assert_layout_is_consistent(db_session)


def test_a_topic_with_learner_progress_is_not_deleted(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    account_id = db_session.scalars(select(Account.id).limit(1)).one()
    leaf = _create(layla, en="Leaf").json()["slug"]
    topic_id = _topic_id(db_session, leaf)
    db_session.add(
        LevelCompletion(
            account_id=account_id,
            topic_id=topic_id,
            depth=1,
            completed_at=datetime.fromisoformat("2026-10-19T10:00:00+03:00"),
        )
    )
    db_session.flush()
    response = layla.delete(f"{BASE}/{leaf}")
    assert (response.status_code, response.json()["code"]) == (409, "topic_has_progress")
    db_session.execute(delete(LevelCompletion).where(LevelCompletion.topic_id == topic_id))
    fork_id = _topic_id(db_session, "fork")
    db_session.add(
        ForkChoice(
            account_id=account_id,
            fork_topic_id=fork_id,
            chosen_topic_id=topic_id,
            updated_at=datetime.fromisoformat("2026-10-19T10:00:00+03:00"),
        )
    )
    db_session.flush()
    assert layla.delete(f"{BASE}/{leaf}").json()["code"] == "topic_has_progress"


@pytest.mark.parametrize(
    ("status", "deleted"),
    [
        ("in_review", False),
        ("accepted", False),
        ("changes_requested", False),
        ("snoozed", False),
        ("duplicate", True),
    ],
)
def test_a_topic_with_open_contributions_is_not_deleted(
    sign_in: Callable[[str | None], TestClient], db_session: Session, status: str, deleted: bool
) -> None:
    layla = sign_in("layla")
    account_id = db_session.scalars(select(Account.id).limit(1)).one()
    leaf = _create(layla, en="Leaf").json()["slug"]
    when = datetime.fromisoformat("2026-10-19T10:00:00+03:00")
    db_session.add(
        Contribution(
            account_id=account_id,
            topic_id=_topic_id(db_session, leaf),
            depth=1,
            kind="article",
            title="A good read",
            url="https://example.org/read",
            reason="Explains it well",
            status=status,
            reviewer_note="Please add a source" if status == "changes_requested" else None,
            decided_at=when if status in {"accepted", "duplicate"} else None,
            # a snoozed row needs its end (item 17 check constraint)
            snoozed_until=when if status == "snoozed" else None,
            submitted_at=when,
        )
    )
    db_session.flush()
    response = layla.delete(f"{BASE}/{leaf}")
    if deleted:
        assert response.status_code == 204
    else:
        assert (response.status_code, response.json()["code"]) == (409, "topic_has_contributions")


def test_live_sessions_of_a_deleted_topic_stay_on_the_path_without_it(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    leaf = _create(layla, en="Leaf").json()["slug"]
    session = db_session.scalars(select(LiveSession).where(LiveSession.level.is_not(None))).first()
    assert session is not None
    session.topic_id = _topic_id(db_session, leaf)
    db_session.flush()
    assert layla.delete(f"{BASE}/{leaf}").status_code == 204
    db_session.refresh(session)
    assert session.topic_id is None
    assert session.level is None


# --- effects ----------------------------------------------------------------------------


def test_every_write_marks_the_path_as_changed_after_a_publish(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    for write in (
        lambda: _create(layla),
        lambda: layla.patch(f"{BASE}/react", json={"title": _title("Renamed")}),
        lambda: layla.delete(f"{BASE}/milestone"),
    ):
        layla.post(f"/api/owner/paths/{WEB}/publish")
        assert (
            layla.get(f"/api/owner/paths/{WEB}/editor").json()["has_unpublished_changes"] is False
        )
        assert write().status_code in {201, 200, 204}
        assert layla.get(f"/api/owner/paths/{WEB}/editor").json()["has_unpublished_changes"] is True


def test_a_new_topic_shows_on_the_visitor_map(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    _create(sign_in("layla"), en="Web Accessibility")
    nodes = sign_in(None).get(f"/api/paths/{WEB}/map").json()["nodes"]
    assert "web-accessibility" in {n["slug"] for n in nodes}
