"""Owner API for the level and resource editor (feature level-editor)."""

from collections.abc import Callable
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.my_roadmap.models import LevelCompletion
from app.roadmap_map.models import LevelOutcome, Resource, TopicLevel
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"
TOPICS = f"/api/owner/paths/{WEB}/topics"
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


def _text(en: str = "Text", ar: str = "نص") -> dict[str, str]:
    return {"ar": ar, "en": en}


def _level_body(**changes: Any) -> dict[str, Any]:
    return {"summary": _text("Summary"), "hours": 5, "checklist": [_text("Do it")], **changes}


def _resource_body(**changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "article",
        "title": _text("A title"),
        "url": "https://example.com/read",
    }
    return {**body, **changes}


def _new_topic(client: TestClient, en: str = "Sandbox") -> str:
    response = client.post(TOPICS, json={"kind": "topic", "title": _text(en), "comes_after": "git"})
    assert response.status_code == 201, response.text
    return str(response.json()["slug"])


def _level_url(topic: str, depth: int = 1) -> str:
    return f"{TOPICS}/{topic}/levels/{depth}"


def _offer(client: TestClient, topic: str, depth: int = 1) -> dict[str, Any]:
    response = client.put(_level_url(topic, depth), json=_level_body())
    assert response.status_code == 200, response.text
    return dict(response.json())


def _add(client: TestClient, topic: str, depth: int = 1, **changes: Any) -> Any:
    return client.post(f"{_level_url(topic, depth)}/resources", json=_resource_body(**changes))


def _fully_detailed(**changes: Any) -> dict[str, Any]:
    details = {
        "about": _text("About"),
        "steps": [_text("Step")],
        "done_when": _text("Done"),
        "tip": _text("Tip"),
    }
    return _resource_body(**{**details, **changes})


def _topic_id(db: Session, slug: str) -> int:
    return db.scalars(
        select(Topic.id)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == WEB, Topic.slug == slug)
    ).one()


# --- access on every route --------------------------------------------------------------

ROUTES = (
    ("get", f"{TOPICS}/javascript/editor", None),
    ("put", f"{TOPICS}/apis/levels/2", _level_body()),
    ("delete", f"{TOPICS}/javascript/levels/3", None),
    ("post", f"{TOPICS}/git/levels/1/resources", _resource_body()),
    ("put", f"{TOPICS}/git/levels/1/resources/0", _resource_body()),
    ("delete", f"{TOPICS}/git/levels/1/resources/0", None),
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
def test_the_owner_and_an_admin_can_use_every_write(
    sign_in: Callable[[str | None], TestClient], who: str
) -> None:
    client = sign_in(who)
    assert client.get(f"{TOPICS}/javascript/editor").status_code == 200
    topic = _new_topic(client)
    assert client.put(_level_url(topic), json=_level_body()).status_code == 200
    created = _add(client, topic)
    assert created.status_code == 201
    url = f"{_level_url(topic)}/resources/{created.json()['id']}"
    assert client.put(url, json=_resource_body()).status_code == 200
    assert client.delete(url).status_code == 204
    assert client.delete(_level_url(topic)).status_code == 204


def test_a_write_without_a_csrf_token_is_refused(app_factory: AppFactory) -> None:
    client = client_for(app_factory())
    client.post(
        "/api/auth/sign-in",
        json={"email": "layla@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert client.put(_level_url("git"), json=_level_body()).status_code == 403
    assert client.post(f"{_level_url('git')}/resources", json=_resource_body()).status_code == 403
    assert client.delete(_level_url("git")).status_code == 403


def test_ids_and_slugs_are_resolved_inside_the_path(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    assert layla.get(f"{TOPICS}/excel/editor").status_code == 404
    assert layla.put(_level_url("excel"), json=_level_body()).status_code == 404
    other = db_session.scalars(
        select(Resource.id)
        .join(TopicLevel, TopicLevel.id == Resource.level_id)
        .join(Topic, Topic.id == TopicLevel.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == "data-analysis")
        .limit(1)
    ).one()
    url = f"{_level_url('git')}/resources/{other}"
    assert layla.put(url, json=_resource_body()).json()["code"] == "resource_not_found"
    assert layla.delete(url).status_code == 404
    mine = _add(layla, "git").json()["id"]
    assert (
        layla.put(f"{_level_url('javascript')}/resources/{mine}", json=_resource_body()).status_code
        == 404
    )


# --- the topic editor -------------------------------------------------------------------


def test_the_topic_editor_lists_three_levels_with_state_and_readiness(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    body = sign_in("layla").get(f"{TOPICS}/git/editor").json()
    assert (body["slug"], body["kind"]) == ("git", "topic")
    assert body["comes_after"]
    assert [level["depth"] for level in body["levels"]] == [1, 2, 3]
    first, second, third = body["levels"]
    assert first["offered"] is True and first["state"] in {"complete", "needs_details"}
    assert first["summary"]["en"] and first["hours"] and first["resources"]
    for resource in first["resources"]:
        assert resource["complete"] == (resource["detail_count"] >= 4)
    assert (second["offered"], second["state"], second["summary"], second["resources"]) == (
        False,
        "unavailable",
        None,
        [],
    )
    assert third["hours"] is None


def test_a_fork_has_no_levels(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    assert layla.get(f"{TOPICS}/fork/editor").json()["levels"] == []
    assert layla.put(_level_url("fork"), json=_level_body()).json()["code"] == "no_levels"
    assert layla.put(_level_url("fork"), json=_level_body()).status_code == 422


def test_the_editor_reads_a_fixed_number_of_statements(
    sign_in: Callable[[str | None], TestClient], engine: Engine
) -> None:
    from sqlalchemy import event

    layla = sign_in("layla")
    counts: list[int] = []
    for slug in ("git", "javascript"):
        statements: list[str] = []

        def count(*args: Any, _into: list[str] = statements) -> None:
            _into.append("x")

        event.listen(engine, "before_cursor_execute", count)
        try:
            assert layla.get(f"{TOPICS}/{slug}/editor").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", count)
        counts.append(len(statements))
    assert counts[0] > 0
    assert counts[0] == counts[1]


# --- levels -----------------------------------------------------------------------------


def test_offering_updating_and_the_prefix_rule(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    skipped = layla.put(_level_url(topic, 2), json=_level_body())
    assert (skipped.status_code, skipped.json()["code"]) == (409, "level_order")
    level = _offer(layla, topic)
    assert (level["offered"], level["state"], level["hours"]) == (True, "needs_details", 5)
    assert _offer(layla, topic, 2)["depth"] == 2
    updated = layla.put(
        _level_url(topic),
        json=_level_body(hours=9, checklist=[_text("One"), _text("Two")]),
    ).json()
    assert updated["hours"] == 9
    assert [item["en"] for item in updated["checklist"]] == ["One", "Two"]
    assert layla.put(_level_url(topic, 4), json=_level_body()).status_code == 422
    assert layla.put(_level_url(topic, 0), json=_level_body()).status_code == 422


def test_a_level_put_keeps_outcomes_and_resources(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    before = db_session.scalar(select(LevelOutcome.level_id).limit(1))
    assert before is not None
    count = len(layla.get(f"{TOPICS}/git/editor").json()["levels"][0]["resources"])
    assert layla.put(_level_url("git"), json=_level_body()).status_code == 200
    assert len(layla.get(f"{TOPICS}/git/editor").json()["levels"][0]["resources"]) == count
    git = _topic_id(db_session, "git")
    level_id = db_session.scalars(
        select(TopicLevel.id).where(TopicLevel.topic_id == git, TopicLevel.depth == 1)
    ).one()
    assert db_session.scalar(select(LevelOutcome.level_id).where(LevelOutcome.level_id == level_id))


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"hours": 0}, 422),
        ({"hours": 1}, 200),
        ({"hours": 500}, 200),
        ({"hours": 501}, 422),
        ({"checklist": [_text()] * 10}, 200),
        ({"checklist": [_text()] * 11}, 422),
        ({"summary": _text("s" * 300, "س" * 300)}, 200),
        ({"summary": _text("s" * 301)}, 422),
        ({"checklist": [_text("c" * 201)]}, 422),
        ({"summary": _text("  ")}, 422),
        ({"extra": 1}, 422),
    ],
)
def test_level_boundaries(
    sign_in: Callable[[str | None], TestClient], changes: dict[str, Any], status: int
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    response = layla.put(_level_url(topic), json=_level_body(**changes))
    assert response.status_code == status
    if status == 422:
        assert response.json()["code"] == "validation_error"


def test_turning_off_a_level_needs_the_deeper_ones_off_first(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    for depth in (1, 2):
        _offer(layla, topic, depth)
    _add(layla, topic, 1)
    blocked = layla.delete(_level_url(topic, 1))
    assert (blocked.status_code, blocked.json()["code"]) == (409, "level_order")
    assert layla.delete(_level_url(topic, 2)).status_code == 204
    assert layla.delete(_level_url(topic, 2)).json()["code"] == "level_not_found"
    assert layla.delete(_level_url(topic, 1)).status_code == 204
    assert [
        level["offered"] for level in layla.get(f"{TOPICS}/{topic}/editor").json()["levels"]
    ] == [False] * 3


def test_a_level_a_learner_completed_is_not_turned_off(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    db_session.add(
        LevelCompletion(
            account_id=db_session.scalars(select(Account.id).limit(1)).one(),
            topic_id=_topic_id(db_session, topic),
            depth=1,
            completed_at=datetime.fromisoformat("2026-10-19T10:00:00+03:00"),
        )
    )
    db_session.flush()
    response = layla.delete(_level_url(topic))
    assert (response.status_code, response.json()["code"]) == (409, "level_has_progress")
    assert layla.get(f"{TOPICS}/{topic}/editor").json()["levels"][0]["offered"] is True


@pytest.mark.parametrize(
    ("status", "deleted"),
    [
        ("in_review", False),
        ("accepted", False),
        ("changes_requested", False),
        ("snoozed", False),
        ("declined", True),
        ("duplicate", True),
    ],
)
def test_a_level_with_open_contributions_is_not_turned_off(
    sign_in: Callable[[str | None], TestClient], db_session: Session, status: str, deleted: bool
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    when = datetime.fromisoformat("2026-10-19T10:00:00+03:00")
    db_session.add(
        Contribution(
            account_id=db_session.scalars(select(Account.id).limit(1)).one(),
            topic_id=_topic_id(db_session, topic),
            depth=1,
            kind="article",
            title="A good read",
            url="https://example.org/read",
            reason="Explains it well",
            status=status,
            reviewer_note="Please add a source",
            decided_at=when if status in {"accepted", "declined", "duplicate"} else None,
            # a snoozed row needs its end (item 17 check constraint)
            snoozed_until=when if status == "snoozed" else None,
            submitted_at=when,
        )
    )
    db_session.flush()
    response = layla.delete(_level_url(topic))
    if deleted:
        assert response.status_code == 204
    else:
        assert (response.status_code, response.json()["code"]) == (409, "level_has_contributions")


# --- resources --------------------------------------------------------------------------


def test_a_resource_language_round_trips_and_an_omitted_one_means_arabic(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    english = _add(layla, topic, language="en").json()
    assert english["language"] == "en"
    assert _add(layla, topic).json()["language"] == "ar"
    url = f"{_level_url(topic)}/resources/{english['id']}"
    assert layla.put(url, json=_resource_body(language="ar")).json()["language"] == "ar"
    assert layla.put(url, json=_resource_body(language="en")).json()["language"] == "en"
    assert layla.put(url, json=_resource_body()).json()["language"] == "ar"  # replace resets it
    bad = _add(layla, topic, language="fr")
    assert (bad.status_code, bad.json()["code"]) == (422, "validation_error")


def test_a_project_is_always_arabic(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    project = _add(layla, topic, kind="project", url=None, language="en").json()
    assert project["language"] == "ar"


def test_a_resource_is_created_replaced_and_deleted_in_order(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    first, second, third = (_add(layla, topic, title=_text(n)).json() for n in "ABC")
    url = f"{_level_url(topic)}/resources"
    replaced = layla.put(
        f"{url}/{second['id']}",
        json=_resource_body(
            kind="video",
            title=_text("B2"),
            meta=_text("1:00"),
            links=[{"label": _text("Docs"), "url": "https://example.com/docs"}],
            steps=[_text("one"), _text("two")],
        ),
    ).json()
    assert (replaced["id"], replaced["kind"], replaced["title"]["en"]) == (
        second["id"],
        "video",
        "B2",
    )
    assert [s["en"] for s in replaced["steps"]] == ["one", "two"]
    assert replaced["links"][0]["url"] == "https://example.com/docs"
    assert layla.delete(f"{url}/{first['id']}").status_code == 204
    level = layla.get(f"{TOPICS}/{topic}/editor").json()["levels"][0]
    assert [r["id"] for r in level["resources"]] == [second["id"], third["id"]]


def test_positions_close_after_a_delete(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    ids = [_add(layla, topic).json()["id"] for _ in range(4)]
    assert layla.delete(f"{_level_url(topic)}/resources/{ids[1]}").status_code == 204
    positions = dict(
        db_session.execute(select(Resource.id, Resource.position).where(Resource.id.in_(ids))).all()
    )
    assert positions == {ids[0]: 1, ids[2]: 2, ids[3]: 3}


def test_a_resource_needs_an_offered_level_and_holds_twenty(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    assert _add(layla, topic).json()["code"] == "level_not_offered"
    _offer(layla, topic)
    for _ in range(20):
        assert _add(layla, topic).status_code == 201
    over = _add(layla, topic)
    assert (over.status_code, over.json()["code"]) == (409, "too_many_resources")


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"url": None}, 422, "validation_error"),
        ({"url": "http://example.com/x"}, 422, "invalid_url"),
        ({"url": "javascript:alert(1)"}, 422, "invalid_url"),
        ({"kind": "project", "url": "https://example.com/p"}, 422, "url_not_allowed"),
        ({"kind": "project", "url": None}, 201, None),
        ({"links": [{"label": _text(), "url": "https://example.com/l"}] * 5}, 201, None),
        (
            {"links": [{"label": _text(), "url": "https://example.com/l"}] * 6},
            422,
            "validation_error",
        ),
        ({"links": [{"label": _text(), "url": "http://example.com/l"}]}, 422, "invalid_url"),
        (
            {"links": [{"label": _text("l" * 81), "url": "https://example.com/l"}]},
            422,
            "validation_error",
        ),
        ({"steps": [_text()] * 10}, 201, None),
        ({"steps": [_text()] * 11}, 422, "validation_error"),
        ({"steps": [_text("s" * 201)]}, 422, "validation_error"),
        ({"title": _text("t" * 160)}, 201, None),
        ({"title": _text("t" * 161)}, 422, "validation_error"),
        ({"meta": _text("m" * 161)}, 422, "validation_error"),
        ({"about": _text("a" * 500)}, 201, None),
        ({"about": _text("a" * 501)}, 422, "validation_error"),
        ({"done_when": _text("d" * 301)}, 422, "validation_error"),
        ({"tip": _text("t" * 301)}, 422, "validation_error"),
        ({"about": {"ar": "نص", "en": None}}, 422, "both_languages"),
        ({"tip": {"ar": "", "en": "Only English"}}, 422, "both_languages"),
        ({"about": {"ar": None, "en": None}, "meta": None}, 201, None),
        ({"kind": "podcast"}, 422, "validation_error"),
        ({"surprise": 1}, 422, "validation_error"),
    ],
)
def test_resource_validation(
    sign_in: Callable[[str | None], TestClient],
    changes: dict[str, Any],
    status: int,
    code: str | None,
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    response = _add(layla, topic, **changes)
    assert response.status_code == status, response.text
    if code is not None:
        assert response.json()["code"] == code
        assert set(response.json()) == ERROR_KEYS
        assert response.json()["fields"]


def test_a_url_is_stored_normalised_and_a_url_of_2049_characters_is_refused(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    assert (
        _add(layla, topic, url="HTTPS://Example.COM/Path").json()["url"]
        == "https://example.com/Path"
    )
    ok = "https://example.com/" + "a" * (2048 - len("https://example.com/"))
    assert _add(layla, topic, url=ok).status_code == 201
    assert _add(layla, topic, url=ok + "a").json()["code"] == "invalid_url"


def test_state_and_complete_follow_the_readiness_rule(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    assert _offer(layla, topic)["state"] == "needs_details"
    thin = _add(layla, topic).json()
    assert (thin["detail_count"], thin["complete"]) == (1, False)
    level = layla.get(f"{TOPICS}/{topic}/editor").json()["levels"][0]
    assert level["state"] == "needs_details"
    full = layla.put(f"{_level_url(topic)}/resources/{thin['id']}", json=_fully_detailed()).json()
    assert (full["detail_count"], full["complete"]) == (5, True)
    four = layla.put(
        f"{_level_url(topic)}/resources/{thin['id']}",
        json=_fully_detailed(tip={"ar": None, "en": None}),
    ).json()
    assert (four["detail_count"], four["complete"]) == (4, True)
    assert layla.get(f"{TOPICS}/{topic}/editor").json()["levels"][0]["state"] == "complete"


def test_untouched_resources_keep_their_ids(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    _offer(layla, topic)
    ids = [_add(layla, topic).json()["id"] for _ in range(2)]
    layla.put(_level_url(topic), json=_level_body(hours=7))
    _add(layla, topic)
    layla.put(f"{_level_url(topic)}/resources/{ids[1]}", json=_resource_body())
    resources = layla.get(f"{TOPICS}/{topic}/editor").json()["levels"][0]["resources"]
    assert [r["id"] for r in resources][:2] == ids


# --- effects ----------------------------------------------------------------------------


def test_the_visitor_sees_new_levels_and_resources_and_loses_a_turned_off_level(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla, visitor = sign_in("layla"), sign_in(None)
    topic = _new_topic(layla)
    _offer(layla, topic)
    _add(layla, topic, title=_text("Visible"))
    levels = visitor.get(f"/api/paths/{WEB}/topics/{topic}").json()["levels"]
    assert [level["depth"] for level in levels] == ["essentials"]
    assert levels[0]["resources"][0]["title"]["en"] == "Visible"
    layla.delete(_level_url(topic))
    assert visitor.get(f"/api/paths/{WEB}/topics/{topic}").json()["levels"] == []


def test_every_write_marks_the_path_as_changed_after_a_publish(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    topic = _new_topic(layla)
    steps: list[Callable[[], Any]] = [
        lambda: layla.put(_level_url(topic), json=_level_body()),
        lambda: _add(layla, topic),
        lambda: layla.delete(_level_url(topic)),
    ]
    for write in steps:
        layla.post(f"/api/owner/paths/{WEB}/publish")
        editor = f"/api/owner/paths/{WEB}/editor"
        assert layla.get(editor).json()["has_unpublished_changes"] is False
        assert write().status_code in {200, 201, 204}, write
        assert layla.get(editor).json()["has_unpublished_changes"] is True
