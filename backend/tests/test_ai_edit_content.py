"""Topic, level and resource edit routes and MCP tools of a model (spec feature 7
`ai-edit-content`, ADR 0018): the path editor's rules and bodies, scope and reach, the audit,
the delete guards, and REST and MCP giving the same answer."""

import json
from collections.abc import Iterator
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall
from app.auth.models import Account
from app.contributions.models import Contribution
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.my_roadmap.models import LevelCompletion
from app.roadmap_map.models import Resource, TopicLevel
from app.roadmaps.models import Topic
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
PATHS = "/api/ai/paths"
MCP = "/api/mcp"
HUMAN_PATH = "web-development"  # live, owned by layla, made by people
EDIT_TOOLS = {
    "create_topic",
    "update_topic",
    "delete_topic",
    "put_level",
    "delete_level",
    "put_position",
    "create_resource",
    "replace_resource",
    "delete_resource",
}


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""

    def clear() -> None:
        with engine.begin() as connection:
            connection.execute(delete(RateLimitCounter))

    clear()
    yield None
    clear()


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": "muna@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    assert browser.put(SETTING, json={"enabled": True}).status_code == 200
    return browser


def _bearer(admin: TestClient, app_factory: AppFactory, scopes: list[str]) -> TestClient:
    issued = admin.post(TOKENS, json={"label": "Claude", "expires_in_days": 30, "scopes": scopes})
    assert issued.status_code == 201, issued.text
    client = client_for(app_factory(ai_paths_per_minute=600, ai_paths_writes_per_minute=600))
    client.headers["Authorization"] = f"Bearer {issued.json()['secret']}"
    return client


@pytest.fixture
def editor(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """May create and edit: its reach is the paths a model made."""
    return _bearer(admin, app_factory, ["paths:create", "paths:edit"])


@pytest.fixture
def wide(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """May edit every path (`paths:all`)."""
    return _bearer(admin, app_factory, ["paths:edit", "paths:all"])


def _t(en: str) -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _new_path(client: TestClient) -> str:
    """A draft path with one topic `start` and no levels."""
    first: dict[str, Any] = {
        "ref": "start",
        "title": _t("Start"),
        "comes_after": None,
        "levels": [],
    }
    body = {"title": _t("Rust"), "summary": _t("Learn it"), "field": "software", "topics": [first]}
    response = client.post(PATHS, json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["path"]["slug"])


def _topic(
    client: TestClient, slug: str, title: str, after: str | None, kind: str = "topic"
) -> str:
    body = {"kind": kind, "title": _t(title), "comes_after": after}
    response = client.post(f"{PATHS}/{slug}/topics", json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["slug"])


def _level_body(hours: int = 4, checklist: list[str] | None = None) -> dict[str, Any]:
    return {
        "summary": _t("Basics"),
        "hours": hours,
        "checklist": [_t(item) for item in (checklist or [])],
    }


def _resource(title: str = "Book", url: str | None = "https://example.com/a") -> dict[str, Any]:
    body: dict[str, Any] = {"kind": "article", "title": _t(title)}
    if url is not None:
        body["url"] = url
    return body


def _level_url(slug: str, topic: str, depth: int) -> str:
    return f"{PATHS}/{slug}/topics/{topic}/levels/{depth}"


def _read(client: TestClient, slug: str) -> dict[str, Any]:
    response = client.get(f"{PATHS}/{slug}")
    assert response.status_code == 200, response.text
    path: dict[str, Any] = response.json()
    return path


def _by_slug(path: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {topic["slug"]: topic for topic in path["topics"]}


def _rpc(client: TestClient, name: str, arguments: dict[str, Any]) -> Any:
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }
    return client.post(MCP, json=message).json()["result"]


def _calls(db_session: Session) -> list[tuple[str, str, str | None]]:
    """The audited content writes so far, oldest first."""
    rows = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id))
    return [(r.tool, r.outcome, r.target) for r in rows if r.tool in EDIT_TOOLS]


def _counts(db_session: Session) -> tuple[int, int, int]:
    return tuple(  # type: ignore[return-value]
        db_session.scalar(select(func.count()).select_from(model)) or 0
        for model in (Topic, TopicLevel, Resource)
    )


# ---- the whole edit, read back through get_path ------------------------------------------------


def test_topics_levels_and_resources_are_edited_and_read_back_as_sent(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    second = _topic(editor, slug, "Second", "start")
    renamed = editor.patch(
        f"{PATHS}/{slug}/topics/{second}", json={"title": _t("Second now"), "from_depth": 2}
    )
    assert renamed.status_code == 200, renamed.text
    assert {node["slug"] for node in renamed.json()["topics"]} == {"start", second}
    checklist = ["One", "Two"]
    level = editor.put(_level_url(slug, "start", 1), json=_level_body(5, checklist))
    assert level.status_code == 200, level.text
    made = editor.post(f"{_level_url(slug, 'start', 1)}/resources", json=_resource())
    assert made.status_code == 201, made.text
    resource_id = made.json()["id"]
    path = _read(editor, slug)
    topics = _by_slug(path)
    assert [t["slug"] for t in path["topics"]] == ["start", second]
    assert topics[second]["title"] == _t("Second now") and topics[second]["from_depth"] == 2
    assert topics[second]["comes_after"] == ["start"]
    first_level = topics["start"]["levels"][0]
    assert (first_level["summary"], first_level["hours"]) == (_t("Basics"), 5)
    assert first_level["checklist"] == [_t(item) for item in checklist]
    assert first_level["resources"] == [made.json()]
    replaced = editor.put(
        f"{_level_url(slug, 'start', 1)}/resources/{resource_id}",
        json=_resource("Video", "https://example.com/v") | {"kind": "video"},
    )
    assert replaced.status_code == 200 and replaced.json()["id"] == resource_id
    swapped = editor.put(_level_url(slug, "start", 1), json=_level_body(6, ["Only"]))
    assert swapped.json()["checklist"] == [_t("Only")]
    assert _by_slug(_read(editor, slug))["start"]["levels"][0]["resources"] == [replaced.json()]
    assert _calls(db_session) == [
        ("create_topic", "changed", f"topic:{second}"),
        ("update_topic", "changed", f"topic:{second}"),
        ("put_level", "changed", "topic:start/level:1"),
        ("create_resource", "changed", f"topic:start/level:1/resource:{resource_id}"),
        ("replace_resource", "changed", f"topic:start/level:1/resource:{resource_id}"),
        ("put_level", "changed", "topic:start/level:1"),
    ]


def test_the_deletes_remove_and_are_audited_as_changes(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    leaf = _topic(editor, slug, "Leaf", "start")
    editor.put(_level_url(slug, leaf, 1), json=_level_body())
    editor.put(_level_url(slug, leaf, 2), json=_level_body())
    first = editor.post(f"{_level_url(slug, leaf, 1)}/resources", json=_resource()).json()["id"]
    editor.post(f"{_level_url(slug, leaf, 1)}/resources", json=_resource("Two")).json()
    assert editor.delete(f"{_level_url(slug, leaf, 1)}/resources/{first}").status_code == 204
    remaining = _by_slug(_read(editor, slug))[leaf]["levels"][0]["resources"]
    assert [r["title"]["en"] for r in remaining] == ["Two"]
    assert editor.delete(_level_url(slug, leaf, 1)).json()["code"] == "level_order"
    assert editor.delete(_level_url(slug, leaf, 2)).status_code == 204
    assert editor.delete(_level_url(slug, leaf, 1)).status_code == 204
    assert editor.delete(f"{PATHS}/{slug}/topics/{leaf}").status_code == 204
    assert list(_by_slug(_read(editor, slug))) == ["start"]
    targets = [call for call in _calls(db_session) if call[0].startswith("delete_")]
    assert ("delete_topic", "changed", f"topic:{leaf}") in targets
    assert ("delete_level", "changed", f"topic:{leaf}/level:1") in targets
    assert ("delete_resource", "changed", f"topic:{leaf}/level:1/resource:{first}") in targets


# ---- reordering and the editor's map rules -----------------------------------------------


def test_a_topic_moves_behind_a_fork_and_another_is_made_first(editor: TestClient) -> None:
    slug = _new_path(editor)
    fork = _topic(editor, slug, "Choose", "start", "fork")
    side = _topic(editor, slug, "Side", "start")
    moved = editor.patch(f"{PATHS}/{slug}/topics/{side}", json={"comes_after": fork})
    assert moved.status_code == 200, moved.text
    topics = _by_slug(_read(editor, slug))
    assert topics[side]["comes_after"] == [fork]
    second_root = editor.patch(f"{PATHS}/{slug}/topics/{side}", json={"comes_after": None})
    assert (second_root.status_code, second_root.json()["code"]) == (422, "needs_parent")


def test_a_cycle_and_a_special_parent_are_refused_and_change_nothing(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    child = _topic(editor, slug, "Child", "start")
    grand = _topic(editor, slug, "Grand", child)
    fork = _topic(editor, slug, "Choose", grand, "fork")
    second_fork = _topic(editor, slug, "Again", child, "fork")
    before = _read(editor, slug)["topics"]
    cycle = editor.patch(f"{PATHS}/{slug}/topics/{child}", json={"comes_after": grand})
    assert (cycle.status_code, cycle.json()["code"]) == (422, "would_cycle")
    special = editor.patch(f"{PATHS}/{slug}/topics/{second_fork}", json={"comes_after": fork})
    assert (special.status_code, special.json()["code"]) == (422, "parent_must_be_topic")
    assert _read(editor, slug)["topics"] == before
    assert [c[:2] for c in _calls(db_session)][-2:] == [("update_topic", "rejected")] * 2


def test_creating_needs_a_parent_and_a_step_holds_one_special_node(editor: TestClient) -> None:
    slug = _new_path(editor)
    orphan = editor.post(
        f"{PATHS}/{slug}/topics", json={"kind": "topic", "title": _t("Orphan"), "comes_after": None}
    )
    assert (orphan.status_code, orphan.json()["code"]) == (422, "needs_parent")
    _topic(editor, slug, "Choose", "start", "fork")
    full = editor.post(
        f"{PATHS}/{slug}/topics",
        json={"kind": "milestone", "title": _t("Mark"), "comes_after": "start"},
    )
    assert (full.status_code, full.json()["code"]) == (422, "step_full")


def test_a_path_has_at_most_sixty_topics(editor: TestClient) -> None:
    slug = _new_path(editor)
    parent = "start"
    for index in range(59):
        parent = _topic(editor, slug, f"Node {index}", parent)
    over = editor.post(
        f"{PATHS}/{slug}/topics",
        json={"kind": "topic", "title": _t("One too many"), "comes_after": parent},
    )
    assert (over.status_code, over.json()["code"]) == (422, "too_many_topics")


def test_an_unknown_topic_is_404_and_a_bad_body_is_422(editor: TestClient) -> None:
    slug = _new_path(editor)
    gone = editor.patch(f"{PATHS}/{slug}/topics/nope", json={"from_depth": 2})
    assert (gone.status_code, gone.json()["code"]) == (404, "topic_not_found")
    assert editor.patch(f"{PATHS}/{slug}/topics/start", json={}).status_code == 422
    assert editor.patch(f"{PATHS}/{slug}/topics/start", json={"from_depth": 4}).status_code == 422
    fork = _topic(editor, slug, "Choose", "start", "fork")
    deep = editor.patch(f"{PATHS}/{slug}/topics/{fork}", json={"from_depth": 2})
    assert deep.json()["code"] == "from_depth_topics_only"


# ---- levels and resources -----------------------------------------------


def test_a_model_marks_a_resource_english_only_through_both_doors(editor: TestClient) -> None:
    slug = _new_path(editor)
    assert editor.put(_level_url(slug, "start", 1), json=_level_body()).status_code == 200
    made = editor.post(
        f"{_level_url(slug, 'start', 1)}/resources", json=_resource() | {"language": "en"}
    )
    assert made.status_code == 201 and made.json()["language"] == "en"
    arguments = {"slug": slug, "topic": "start", "depth": 1, "id": made.json()["id"]}
    kept = _rpc(editor, "replace_resource", arguments | _resource() | {"language": "en"})
    assert kept["structuredContent"]["language"] == "en"
    reset = _rpc(editor, "replace_resource", arguments | _resource())
    assert reset["structuredContent"]["language"] == "ar"
    tools = editor.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).json()
    schema = next(t for t in tools["result"]["tools"] if t["name"] == "create_resource")
    assert "language" in schema["inputSchema"]["properties"]


def test_level_and_resource_rules_come_through(editor: TestClient) -> None:
    slug = _new_path(editor)
    fork = _topic(editor, slug, "Choose", "start", "fork")
    assert editor.put(_level_url(slug, "start", 2), json=_level_body()).json()["code"] == (
        "level_order"
    )
    assert editor.put(_level_url(slug, fork, 1), json=_level_body()).json()["code"] == "no_levels"
    for depth in (0, 4):
        assert editor.put(_level_url(slug, "start", depth), json=_level_body()).status_code == 422
    unoffered = editor.post(f"{_level_url(slug, 'start', 1)}/resources", json=_resource())
    assert (unoffered.status_code, unoffered.json()["code"]) == (409, "level_not_offered")
    assert editor.put(_level_url(slug, "start", 1), json=_level_body()).status_code == 200
    same = _resource(url="https://example.com/same")
    for _ in range(20):
        assert (
            editor.post(f"{_level_url(slug, 'start', 1)}/resources", json=same).status_code == 201
        )
    over = editor.post(f"{_level_url(slug, 'start', 1)}/resources", json=same)
    assert (over.status_code, over.json()["code"]) == (409, "too_many_resources")
    editor.put(_level_url(slug, "start", 2), json=_level_body())
    assert editor.post(f"{_level_url(slug, 'start', 2)}/resources", json=same).status_code == 201


@pytest.mark.parametrize(
    ("body", "status", "code", "key"),
    [
        (
            _resource("P", "https://example.com/p") | {"kind": "project"},
            422,
            "url_not_allowed",
            "url",
        ),
        (_resource(url="http://example.com/a"), 422, "invalid_url", "url"),
        (_resource(url="https://user:pw@example.com/a"), 422, "invalid_url", "url"),
        (_resource(url="https://10.0.0.1/a"), 422, "invalid_url", "url"),
        (_resource(url="https://example.com/" + "a" * 2048), 422, "invalid_url", "url"),
        (
            _resource() | {"links": [{"label": _t("L"), "url": "http://example.com"}]},
            422,
            "invalid_url",
            "links.0.url",
        ),
        (_resource() | {"about": {"ar": "نص", "en": None}}, 422, "both_languages", "about"),
        (_resource() | {"kind": "podcast"}, 422, "validation_error", "kind"),
    ],
)
def test_resource_bodies_are_refused_with_the_editors_codes(
    editor: TestClient,
    db_session: Session,
    body: dict[str, Any],
    status: int,
    code: str,
    key: str,
) -> None:
    slug = _new_path(editor)
    editor.put(_level_url(slug, "start", 1), json=_level_body())
    before = _counts(db_session)
    response = editor.post(f"{_level_url(slug, 'start', 1)}/resources", json=body)
    assert (response.status_code, response.json()["code"]) == (status, code), response.text
    assert key in response.json()["fields"]
    assert _counts(db_session) == before


def test_a_resource_of_another_topic_or_path_is_404(editor: TestClient) -> None:
    slug, other = _new_path(editor), _new_path(editor)
    for path in (slug, other):
        editor.put(_level_url(path, "start", 1), json=_level_body())
    foreign = editor.post(f"{_level_url(other, 'start', 1)}/resources", json=_resource()).json()
    url = f"{_level_url(slug, 'start', 1)}/resources/{foreign['id']}"
    for response in (editor.put(url, json=_resource()), editor.delete(url)):
        assert (response.status_code, response.json()["code"]) == (404, "resource_not_found")
    assert len(_by_slug(_read(editor, other))["start"]["levels"][0]["resources"]) == 1


# ---- delete guards and reach -----------------------------------------------


def test_the_deletes_refuse_what_others_depend_on_and_delete_nothing(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    leaf = _topic(editor, slug, "Leaf", "start")
    editor.put(_level_url(slug, leaf, 1), json=_level_body())
    followers = editor.delete(f"{PATHS}/{slug}/topics/start")
    assert (followers.status_code, followers.json()["code"]) == (409, "topic_has_followers")
    leaf_id = db_session.scalars(select(Topic.id).where(Topic.slug == leaf)).one()
    account_id = db_session.scalars(select(Account.id).limit(1)).one()
    when = datetime.fromisoformat("2026-10-19T10:00:00+03:00")
    done = LevelCompletion(account_id=account_id, topic_id=leaf_id, depth=1, completed_at=when)
    db_session.add(done)
    db_session.flush()
    before = _counts(db_session)
    assert editor.delete(_level_url(slug, leaf, 1)).json()["code"] == "level_has_progress"
    assert editor.delete(f"{PATHS}/{slug}/topics/{leaf}").json()["code"] == "topic_has_progress"
    db_session.delete(done)
    contribution = Contribution(
        account_id=account_id,
        topic_id=leaf_id,
        depth=1,
        kind="article",
        title="A good read",
        url="https://example.org/read",
        reason="Explains it well",
        status="in_review",
        submitted_at=when,
    )
    db_session.add(contribution)
    db_session.flush()
    assert editor.delete(_level_url(slug, leaf, 1)).json()["code"] == "level_has_contributions"
    assert (
        editor.delete(f"{PATHS}/{slug}/topics/{leaf}").json()["code"] == "topic_has_contributions"
    )
    assert _counts(db_session) == before
    assert [c[:2] for c in _calls(db_session)].count(("delete_topic", "rejected")) == 3


def test_a_path_out_of_reach_cannot_be_edited_or_deleted_without_paths_all(
    editor: TestClient, wide: TestClient, db_session: Session
) -> None:
    before = _counts(db_session)
    topic = "html"
    attempts = (
        editor.post(
            f"{PATHS}/{HUMAN_PATH}/topics",
            json={"kind": "topic", "title": _t("X"), "comes_after": topic},
        ),
        editor.patch(f"{PATHS}/{HUMAN_PATH}/topics/{topic}", json={"from_depth": 2}),
        editor.delete(f"{PATHS}/{HUMAN_PATH}/topics/{topic}"),
        editor.put(_level_url(HUMAN_PATH, topic, 1), json=_level_body()),
        editor.delete(_level_url(HUMAN_PATH, topic, 1)),
        editor.post(f"{_level_url(HUMAN_PATH, topic, 1)}/resources", json=_resource()),
        editor.put(f"{_level_url(HUMAN_PATH, topic, 1)}/resources/1", json=_resource()),
        editor.delete(f"{_level_url(HUMAN_PATH, topic, 1)}/resources/1"),
        editor.delete(f"{PATHS}/Bad Slug!/topics/{topic}"),
    )
    for response in attempts:
        assert (response.status_code, response.json()["code"]) == (404, "path_not_found")
    assert _counts(db_session) == before
    assert all(call[1] == "rejected" for call in _calls(db_session))
    assert (
        wide.patch(f"{PATHS}/{HUMAN_PATH}/topics/{topic}", json={"from_depth": 1}).status_code
        == 200
    )
    leaf = _by_slug(_read(wide, HUMAN_PATH))
    last = [slug for slug, node in leaf.items() if node["kind"] == "topic"][-1]
    wide_delete = wide.delete(f"{PATHS}/{HUMAN_PATH}/topics/{last}")
    assert wide_delete.status_code in (204, 409)


def test_a_wide_token_can_delete_on_an_ai_path(wide: TestClient, editor: TestClient) -> None:
    slug = _new_path(editor)
    leaf = _topic(editor, slug, "Leaf", "start")
    assert wide.delete(f"{PATHS}/{slug}/topics/{leaf}").status_code == 204


def test_a_topic_id_of_another_path_is_404_and_changes_nothing(
    editor: TestClient, db_session: Session
) -> None:
    mine, other = _new_path(editor), _new_path(editor)
    leaf = _topic(editor, other, "Leaf", "start")
    before = _counts(db_session)
    for response in (
        editor.delete(f"{PATHS}/{mine}/topics/{leaf}"),
        editor.patch(f"{PATHS}/{mine}/topics/{leaf}", json={"from_depth": 2}),
        editor.put(_level_url(mine, leaf, 1), json=_level_body()),
    ):
        assert (response.status_code, response.json()["code"]) == (404, "topic_not_found")
    assert _counts(db_session) == before


# ---- scope, switch, limit -----------------------------------------------


def test_scope_switch_and_write_limit(
    admin: TestClient, app_factory: AppFactory, editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    create_only = _bearer(admin, app_factory, ["paths:create"])
    denied = create_only.post(
        f"{PATHS}/{slug}/topics", json={"kind": "topic", "title": _t("X"), "comes_after": "start"}
    )
    assert (denied.status_code, denied.json()["code"]) == (403, "insufficient_scope")
    assert _calls(db_session)[-1] == ("create_topic", "denied", None)
    signed_out = client_for(app_factory()).delete(f"{PATHS}/{slug}/topics/start")
    assert signed_out.status_code == 401
    assert admin.put(SETTING, json={"enabled": False}).status_code == 200
    off = editor.delete(f"{PATHS}/{slug}/topics/start")
    assert (off.status_code, off.json()["code"]) == (403, "ai_paths_disabled")


def test_the_write_limit_applies_to_content_writes(
    admin: TestClient, app_factory: AppFactory
) -> None:
    issued = admin.post(
        TOKENS, json={"label": "L", "expires_in_days": 30, "scopes": ["paths:create", "paths:edit"]}
    )
    limited = client_for(app_factory(ai_paths_per_minute=600, ai_paths_writes_per_minute=2))
    limited.headers["Authorization"] = f"Bearer {issued.json()['secret']}"
    slug = _new_path(limited)  # write 1
    assert limited.patch(f"{PATHS}/{slug}/topics/start", json={"from_depth": 1}).status_code == 200
    third = limited.patch(f"{PATHS}/{slug}/topics/start", json={"from_depth": 1})
    assert (third.status_code, third.json()["code"]) == (429, "rate_limited")


# ---- MCP -----------------------------------------------


def test_mcp_lists_the_tools_by_scope_with_real_limits(
    admin: TestClient, app_factory: AppFactory, editor: TestClient
) -> None:
    def names(client: TestClient) -> set[str]:
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        return {t["name"] for t in client.post(MCP, json=message).json()["result"]["tools"]}

    assert names(editor) >= EDIT_TOOLS
    assert not EDIT_TOOLS & names(_bearer(admin, app_factory, ["paths:create"]))
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    tools = {t["name"]: t for t in editor.post(MCP, json=message).json()["result"]["tools"]}
    assert tools["put_level"]["inputSchema"]["required"] == [
        "slug",
        "topic",
        "depth",
        "summary",
        "hours",
        "checklist",
    ]
    assert tools["create_topic"]["inputSchema"]["required"][0] == "slug"
    blob = json.dumps({name: tools[name]["inputSchema"] for name in EDIT_TOOLS})
    assert '"maxLength": 2000' not in blob and '"maxLength": 1000' not in blob
    assert tools["put_level"]["inputSchema"]["properties"]["hours"]["maximum"] == 500
    for name in ("delete_topic", "delete_level", "delete_resource"):
        assert tools[name]["annotations"]["destructiveHint"] is True
        assert "DESTRUCTIVE" in tools[name]["description"]
    assert tools["put_level"]["annotations"]["destructiveHint"] is False


def test_mcp_and_rest_give_the_same_answer_and_refusals_are_errors(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    created = _rpc(
        editor,
        "create_topic",
        {"slug": slug, "kind": "topic", "title": _t("Two"), "comes_after": "start"},
    )
    assert created["isError"] is False
    leaf = created["structuredContent"]["slug"]
    level = _rpc(
        editor, "put_level", {"slug": slug, "topic": leaf, "depth": 1, **_level_body(3, ["A"])}
    )
    assert level["structuredContent"] == _by_slug(_read(editor, slug))[leaf]["levels"][0]
    rest = editor.put(_level_url(slug, leaf, 1), json=_level_body(3, ["A"]))
    assert rest.json() == level["structuredContent"]
    made = _rpc(editor, "create_resource", {"slug": slug, "topic": leaf, "depth": 1, **_resource()})
    resource_id = made["structuredContent"]["id"]
    replaced = _rpc(
        editor,
        "replace_resource",
        {"slug": slug, "topic": leaf, "depth": 1, "id": resource_id, **_resource("New")},
    )
    assert replaced["structuredContent"]["title"] == _t("New")
    gone = _rpc(
        editor, "delete_resource", {"slug": slug, "topic": leaf, "depth": 1, "id": resource_id}
    )
    assert gone["structuredContent"] == {"deleted": f"topic:{leaf}/level:1/resource:{resource_id}"}
    refused = _rpc(
        editor,
        "create_resource",
        {"slug": slug, "topic": leaf, "depth": 1, **_resource(url="http://x.com")},
    )
    assert refused["isError"] is True
    assert json.loads(refused["content"][0]["text"])["code"] == "invalid_url"
    missing = _rpc(editor, "delete_topic", {"slug": slug})
    assert (
        missing["isError"] is True
        and "topic" in json.loads(missing["content"][0]["text"])["fields"]
    )
    extra = _rpc(editor, "delete_level", {"slug": slug, "topic": leaf, "depth": 1, "extra": 1})
    assert extra["isError"] is True
    foreign = _rpc(editor, "delete_topic", {"slug": HUMAN_PATH, "topic": "html"})
    assert json.loads(foreign["content"][0]["text"])["code"] == "path_not_found"
    assert (
        _rpc(editor, "delete_level", {"slug": slug, "topic": leaf, "depth": 1})["isError"] is False
    )
    assert _rpc(editor, "delete_topic", {"slug": slug, "topic": leaf})["isError"] is False
    assert [c[:2] for c in _calls(db_session)][-1] == ("delete_topic", "changed")


def test_mcp_with_a_create_only_token_is_403_and_audited_denied(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    create_only = _bearer(admin, app_factory, ["paths:create"])
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "delete_topic", "arguments": {"slug": "x", "topic": "y"}},
    }
    response = create_only.post(MCP, json=message)
    assert (response.status_code, response.json()["code"]) == (403, "insufficient_scope")
    assert _calls(db_session)[-1] == ("delete_topic", "denied", None)


# ---- cross-path ids, a refused resource body and scope denial on REST ------------------------


def test_a_comes_after_topic_of_another_path_is_404_and_changes_nothing(
    editor: TestClient, db_session: Session
) -> None:
    mine, other = _new_path(editor), _new_path(editor)
    leaf = _topic(editor, other, "Leaf", "start")
    mine_leaf = _topic(editor, mine, "Mine", "start")
    before = _counts(db_session)
    created = editor.post(
        f"{PATHS}/{mine}/topics", json={"kind": "topic", "title": _t("X"), "comes_after": leaf}
    )
    moved = editor.patch(f"{PATHS}/{mine}/topics/{mine_leaf}", json={"comes_after": leaf})
    for response in (created, moved):
        assert (response.status_code, response.json()["code"]) == (404, "topic_not_found")
    assert _counts(db_session) == before
    assert _by_slug(_read(editor, other))[leaf]["comes_after"] == ["start"]


def test_a_resource_or_level_delete_on_a_topic_of_another_path_is_404(
    editor: TestClient, db_session: Session
) -> None:
    mine, other = _new_path(editor), _new_path(editor)
    leaf = _topic(editor, other, "Leaf", "start")
    editor.put(_level_url(other, leaf, 1), json=_level_body())
    before = _counts(db_session)
    for response in (
        editor.post(f"{_level_url(mine, leaf, 1)}/resources", json=_resource()),
        editor.delete(_level_url(mine, leaf, 1)),
    ):
        assert (response.status_code, response.json()["code"]) == (404, "topic_not_found")
    assert _counts(db_session) == before


def test_a_refused_create_resource_body_is_audited_rejected(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    editor.put(_level_url(slug, "start", 1), json=_level_body())
    response = editor.post(
        f"{_level_url(slug, 'start', 1)}/resources", json=_resource(url="http://example.com")
    )
    assert (response.status_code, response.json()["code"]) == (422, "invalid_url")
    assert _calls(db_session)[-1][:2] == ("create_resource", "rejected")


def test_a_create_only_token_is_403_and_audited_denied_on_the_rest_routes(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    create_only = _bearer(admin, app_factory, ["paths:create"])
    level, resources = _level_url("x", "y", 1), f"{_level_url('x', 'y', 1)}/resources"
    attempts = (
        ("create_topic", "POST", f"{PATHS}/x/topics", {"kind": "topic"}),
        ("put_level", "PUT", level, _level_body()),
        ("create_resource", "POST", resources, _resource()),
    )
    for tool, method, url, body in attempts:
        response = create_only.request(method, url, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "insufficient_scope")
        assert _calls(db_session)[-1] == (tool, "denied", None)


# ---- per-depth map positions ---------------------------------------------------------------


def _position_url(slug: str, topic: str, depth: int) -> str:
    return f"{PATHS}/{slug}/topics/{topic}/positions/{depth}"


def test_a_depth_position_is_set_replaced_and_cleared(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    first = editor.put(_position_url(slug, "start", 2), json={"map_x": 120, "map_y": 340})
    assert first.status_code == 200, first.text
    at_two = [p for p in first.json()["positions"] if p["depth"] == 2]
    assert [(p["map_x"], p["map_y"]) for p in at_two] == [(120, 340)]
    replaced = editor.put(_position_url(slug, "start", 2), json={"map_x": 2000, "map_y": 0})
    assert [(p["map_x"], p["map_y"]) for p in replaced.json()["positions"]] == [(2000, 0)]
    cleared = editor.put(_position_url(slug, "start", 2), json={"map_x": None, "map_y": None})
    assert cleared.status_code == 200 and cleared.json()["positions"] == []
    again = editor.put(_position_url(slug, "start", 2), json={"map_x": None, "map_y": None})
    assert again.status_code == 200 and again.json()["positions"] == []
    targets = [(c[0], c[1], c[2]) for c in _calls(db_session)]
    assert targets == [("put_position", "changed", "topic:start/position:2")] * 4


def test_a_depth_position_is_validated_like_the_editors(
    editor: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    url = _position_url(slug, "start", 1)
    for body in (
        {"map_x": -1, "map_y": 0},
        {"map_x": 0, "map_y": 2001},
        {"map_x": 5, "map_y": None},
        {"map_x": 5},
        {"map_x": 5, "map_y": 5, "extra": 1},
        {"map_x": "a", "map_y": 5},
    ):
        response = editor.put(url, json=body)
        assert (response.status_code, response.json()["code"]) == (422, "validation_error"), body
    for depth in (0, 4):
        response = editor.put(_position_url(slug, "start", depth), json={"map_x": 1, "map_y": 1})
        assert response.status_code == 422
    assert _calls(db_session) == []  # a refused body or path never reaches the audit as a change


def test_a_depth_position_of_a_topic_of_another_path_is_404(
    editor: TestClient, db_session: Session
) -> None:
    mine, other = _new_path(editor), _new_path(editor)
    leaf = _topic(editor, other, "Leaf", "start")
    response = editor.put(_position_url(mine, leaf, 1), json={"map_x": 5, "map_y": 5})
    assert (response.status_code, response.json()["code"]) == (404, "topic_not_found")
    assert _calls(db_session)[-1][:2] == ("put_position", "rejected")
    unknown = editor.put(_position_url(mine, "nope", 1), json={"map_x": 5, "map_y": 5})
    assert unknown.json()["code"] == "topic_not_found"


def test_depth_positions_follow_the_token_reach_scope_and_switch(
    admin: TestClient,
    app_factory: AppFactory,
    editor: TestClient,
    wide: TestClient,
    db_session: Session,
) -> None:
    body = {"map_x": 10, "map_y": 10}
    assert editor.put(_position_url(HUMAN_PATH, "html", 1), json=body).json()["code"] == (
        "path_not_found"
    )
    assert wide.put(_position_url(HUMAN_PATH, "html", 1), json=body).status_code == 200
    create_only = _bearer(admin, app_factory, ["paths:create"])
    denied = create_only.put(_position_url("x", "y", 1), json=body)
    assert (denied.status_code, denied.json()["code"]) == (403, "insufficient_scope")
    assert _calls(db_session)[-1] == ("put_position", "denied", None)
    assert admin.put(SETTING, json={"enabled": False}).status_code == 200
    off = editor.put(_position_url("x", "y", 1), json=body)
    assert (off.status_code, off.json()["code"]) == (403, "ai_paths_disabled")


def test_mcp_put_position_lists_by_scope_and_matches_rest(
    admin: TestClient, app_factory: AppFactory, editor: TestClient
) -> None:
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    listed = editor.post(MCP, json=message).json()["result"]["tools"]
    tool = next(t for t in listed if t["name"] == "put_position")
    properties = tool["inputSchema"]["properties"]
    assert tool["inputSchema"]["required"] == ["slug", "topic", "depth", "map_x", "map_y"]
    for key in ("map_x", "map_y"):
        number = next(b for b in properties[key]["anyOf"] if b["type"] == "integer")
        assert (number["minimum"], number["maximum"]) == (0, 2000)
    assert "2000" in tool["description"] and tool["annotations"]["destructiveHint"] is False
    only_create = _bearer(admin, app_factory, ["paths:create"])
    names = {t["name"] for t in only_create.post(MCP, json=message).json()["result"]["tools"]}
    assert "put_position" not in names
    slug = _new_path(editor)
    arguments = {"slug": slug, "topic": "start", "depth": 3, "map_x": 7, "map_y": 8}
    over_mcp = _rpc(editor, "put_position", arguments)
    assert over_mcp["isError"] is False
    rest = editor.put(_position_url(slug, "start", 3), json={"map_x": 7, "map_y": 8})
    assert rest.json() == over_mcp["structuredContent"]
    bad = _rpc(editor, "put_position", {**arguments, "map_x": 2001})
    assert bad["isError"] is True
    assert "map_x" in json.loads(bad["content"][0]["text"])["fields"]
    foreign = _rpc(editor, "put_position", {**arguments, "slug": HUMAN_PATH, "topic": "html"})
    assert json.loads(foreign["content"][0]["text"])["code"] == "path_not_found"
