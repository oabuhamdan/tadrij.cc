"""The read tools `list_owners`, `list_paths` and `get_path` (spec feature 4 `ai-read`, ADR 0018),
on REST and MCP: reach, shape, limits, fixed statement counts and the editor's own numbers."""

import json
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, select
from sqlalchemy.orm import Session

from app.admin_paths import service as admin_paths
from app.admin_paths.schemas import AdminPathCreateForm
from app.ai_paths.models import AiPathCall
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
CREATE = "/api/ai/paths"
OWNERS = "/api/ai/owners"
PATHS = "/api/ai/paths"
MCP = "/api/mcp"
HUMAN_PATH = "web-development"  # live, owned by layla, made by people
READ_TOOLS = ["list_fields", "list_owners", "list_paths", "get_path"]
NOT_FOUND = {"code": "path_not_found", "message": "No such path.", "fields": {}}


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
    client = client_for(app_factory(ai_paths_per_minute=600))
    client.headers["Authorization"] = f"Bearer {issued.json()['secret']}"
    return client


@pytest.fixture
def plain(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """A token that may only create: its reach is the paths it made."""
    return _bearer(admin, app_factory, ["paths:create"])


@pytest.fixture
def wide(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """A token with `paths:all`: its reach is every path."""
    return _bearer(admin, app_factory, ["paths:edit", "paths:all"])


def _t(en: str) -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _topic(ref: str, after: str | None, *, levels: int = 2) -> dict[str, Any]:
    level = {
        "summary": _t("Summary"),
        "hours": 5,
        "checklist": [_t("Do it"), _t("Check it")],
        "resources": [{"kind": "article", "title": _t("Read"), "url": "https://example.com/a"}],
    }
    return {
        "ref": ref,
        "title": _t(ref),
        "comes_after": after,
        "levels": [level] * levels,
    }


def _create(client: TestClient, title: str, topics: int = 2) -> str:
    chain = [_topic(f"t{i}", f"t{i - 1}" if i else None) for i in range(topics)]
    body = {"title": _t(title), "summary": _t("Learn it"), "field": "software", "topics": chain}
    response = client.post(CREATE, json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["path"]["slug"])


def _rpc(client: TestClient, name: str, arguments: dict[str, Any] | None = None) -> Any:
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments or {}},
    }
    return client.post(MCP, json=message).json()["result"]


def _statements(engine: Engine, call: Any) -> int:
    seen: list[str] = []

    def count(*args: Any) -> None:
        seen.append(args[2])

    event.listen(engine, "before_cursor_execute", count)
    try:
        call()
    finally:
        event.remove(engine, "before_cursor_execute", count)
    # SAVEPOINT and RELEASE lines come from the test session's own nested transaction.
    return len([sql for sql in seen if sql.lstrip().upper().startswith(("SELECT", "INSERT"))])


def _calls(db_session: Session) -> list[tuple[str, str, int | None]]:
    rows = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id))
    return [(row.tool, row.outcome, row.path_id) for row in rows]


# --- list_owners ---------------------------------------------------------------------------


def test_owners_are_slug_and_name_in_the_admin_order(
    admin: TestClient, plain: TestClient, db_session: Session
) -> None:
    response = plain.get(OWNERS)
    assert response.status_code == 200
    page = response.json()
    admin_page = admin.get("/api/admin/paths/owner-options?limit=100").json()
    assert [i["slug"] for i in page["items"]] == [i["slug"] for i in admin_page["items"]]
    assert page["total"] == admin_page["total"] and page["items"]
    assert all(set(item) == {"slug", "name"} for item in page["items"])
    assert "@" not in json.dumps(page) and "has_account" not in json.dumps(page)
    assert _calls(db_session) == [("list_owners", "listed", None)]


@pytest.mark.parametrize(
    ("query", "ok"),
    [
        ("limit=1", True),
        ("limit=100", True),
        ("limit=0", False),
        ("limit=101", False),
        ("offset=0", True),
        ("offset=10000", True),
        ("offset=10001", False),
        ("offset=-1", False),
    ],
)
def test_owner_paging_limits(plain: TestClient, query: str, ok: bool) -> None:
    status = plain.get(f"{OWNERS}?{query}").status_code
    assert status == (200 if ok else 422)


# --- list_paths ----------------------------------------------------------------------------


def test_a_plain_token_lists_only_the_paths_a_model_made(
    plain: TestClient, wide: TestClient, db_session: Session
) -> None:
    mine = _create(plain, "Rust basics", topics=3)
    page = plain.get(PATHS).json()
    assert page["total"] == 1 and page["limit"] == 20
    (row,) = page["items"]
    assert row["slug"] == mine and row["title"] == _t("Rust basics")
    assert row["status"] == "draft" and set(row["field"]) == {"slug", "name"}
    assert set(row) == {"slug", "title", "status", "field", "created_by_ai", "topics", "go_live"}
    assert row["created_by_ai"] is True and row["topics"] == 3
    assert row["go_live"]["ready"] is False and "advice" not in row["go_live"]
    assert plain.get(f"{PATHS}?status=live").json() == {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0,
    }
    everything = wide.get(f"{PATHS}?limit=50").json()
    slugs = [r["slug"] for r in everything["items"]]
    assert HUMAN_PATH in slugs and mine in slugs
    flags = {r["slug"]: r["created_by_ai"] for r in everything["items"]}
    assert flags[HUMAN_PATH] is False and flags[mine] is True
    live = wide.get(f"{PATHS}?status=live&limit=50").json()
    assert all(r["status"] == "live" for r in live["items"]) and live["total"] >= 1
    assert _calls(db_session)[1] == ("list_paths", "listed", None)


def test_paths_come_in_catalogue_order_and_page(wide: TestClient, db_session: Session) -> None:
    first = wide.get(f"{PATHS}?limit=50").json()
    ordered = [r["slug"] for r in first["items"]]
    assert ordered == [r["slug"] for r in wide.get(f"{PATHS}?limit=50").json()["items"]]
    second = wide.get(f"{PATHS}?limit=2&offset=1").json()
    assert [r["slug"] for r in second["items"]] == ordered[1:3]
    assert second["total"] == first["total"] == len(ordered)


@pytest.mark.parametrize(
    "query", ["status=archived", "limit=0", "limit=51", "offset=10001", "offset=-1"]
)
def test_path_list_rejects_bad_queries(plain: TestClient, query: str) -> None:
    assert plain.get(f"{PATHS}?{query}").status_code == 422


def test_listing_costs_the_same_statements_for_two_paths_and_for_twenty_five(
    wide: TestClient, engine: Engine, db_session: Session
) -> None:
    assert wide.get(PATHS).status_code == 200  # warm-up: stamps the token's last use
    two = _statements(engine, lambda: wide.get(f"{PATHS}?limit=2"))
    for number in range(25):
        form = AdminPathCreateForm.model_validate(
            {"title": _t(f"Filler {number}"), "summary": _t("Filler"), "field": "software"}
        )
        admin_paths.create_path(db_session, form, 1)
    many = _statements(engine, lambda: wide.get(f"{PATHS}?limit=50"))
    assert wide.get(f"{PATHS}?limit=50").json()["total"] >= 25
    assert many == two


# --- get_path ------------------------------------------------------------------------------


def test_get_path_returns_the_whole_path(plain: TestClient, db_session: Session) -> None:
    slug = _create(plain, "Rust basics", topics=3)
    response = plain.get(f"{PATHS}/{slug}")
    assert response.status_code == 200, response.text
    path = response.json()
    assert path["slug"] == slug and path["status"] == "draft" and path["created_by_ai"] is True
    assert path["go_live"]["ready"] is False
    assert path["go_live"]["missing"] == ["audience", "hours"]  # the issuer owns it
    assert "not_reviewed" in path["go_live"]["advice"]
    assert path["owner"] is not None and path["links"] == []
    assert path["editor_url"].endswith(f"/owner/editor?path={slug}")
    topics = path["topics"]
    assert len(topics) == 3
    assert topics[0]["comes_after"] == [] and topics[1]["comes_after"] == [topics[0]["slug"]]
    assert all(t["kind"] == "topic" and t["from_depth"] == 1 for t in topics)
    levels = topics[0]["levels"]
    assert [lv["depth"] for lv in levels] == [1, 2, 3]
    assert [lv["offered"] for lv in levels] == [True, True, False]
    assert len(levels[0]["checklist"]) == 2
    assert isinstance(levels[0]["resources"][0]["id"], int)
    assert _calls(db_session)[-1][:2] == ("get_path", "listed")
    assert _calls(db_session)[-1][2] is not None


def test_a_human_path_equals_what_the_editor_returns(
    wide: TestClient, app_factory: AppFactory
) -> None:
    owner = with_csrf(client_for(app_factory()))
    body = {"email": "layla@tadrij.example", "password": get_settings().demo_account_password}
    assert owner.post("/api/auth/sign-in", json=body).status_code == 200
    path = wide.get(f"{PATHS}/{HUMAN_PATH}").json()
    assert path["created_by_ai"] is False and path["status"] == "live"
    assert path["owner"]["slug"] and set(path["owner"]) == {"slug", "name"}
    assert path["go_live"]["ready"] is True
    overview = owner.get(f"/api/owner/paths/{HUMAN_PATH}/editor").json()
    assert [t["slug"] for t in path["topics"]] == [t["slug"] for t in overview["topics"]]
    assert path["links"] == overview["links"] and len(path["topics"]) > 3
    for topic in path["topics"]:
        editor = owner.get(f"/api/owner/paths/{HUMAN_PATH}/topics/{topic['slug']}/editor").json()
        assert topic["levels"] == editor["levels"]
        assert topic["comes_after"] == [p["slug"] for p in editor["comes_after"]]
    assert any(lv["resources"] for t in path["topics"] for lv in t["levels"])


def test_get_path_costs_the_same_statements_for_three_topics_and_for_thirty(
    plain: TestClient, engine: Engine
) -> None:
    three = _create(plain, "Three", topics=3)
    thirty = _create(plain, "Thirty", topics=30)
    few = _statements(engine, lambda: plain.get(f"{PATHS}/{three}"))
    many = _statements(engine, lambda: plain.get(f"{PATHS}/{thirty}"))
    assert len(plain.get(f"{PATHS}/{thirty}").json()["topics"]) == 30
    assert many == few


@pytest.mark.parametrize("slug", ["no-such-path", "Bad_Slug!", "x" * 300, HUMAN_PATH])
def test_an_unknown_malformed_or_out_of_reach_path_is_one_404(plain: TestClient, slug: str) -> None:
    """The human-made `web-development` exists, yet answers exactly like an unknown slug."""
    response = plain.get(f"{PATHS}/{slug}")
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    result = _rpc(plain, "get_path", {"slug": slug})
    assert result["isError"] is True and "structuredContent" not in result
    assert json.loads(result["content"][0]["text"]) == NOT_FOUND


def test_a_token_with_all_reaches_a_human_path_and_a_plain_one_does_not(
    plain: TestClient, wide: TestClient
) -> None:
    assert wide.get(f"{PATHS}/{HUMAN_PATH}").status_code == 200
    assert plain.get(f"{PATHS}/{HUMAN_PATH}").status_code == 404
    assert _rpc(wide, "get_path", {"slug": HUMAN_PATH})["isError"] is False
    assert _rpc(plain, "get_path", {"slug": HUMAN_PATH})["isError"] is True
    assert HUMAN_PATH not in [r["slug"] for r in plain.get(PATHS).json()["items"]]


def test_a_very_long_slug_is_the_same_404_over_rest_and_mcp(plain: TestClient) -> None:
    slug = "a" * 3000
    assert plain.get(f"{PATHS}/{slug}").json() == NOT_FOUND
    result = _rpc(plain, "get_path", {"slug": slug})
    assert result["isError"] is True
    assert json.loads(result["content"][0]["text"])["code"] == "path_not_found"


def test_any_aicreated_path_is_in_reach_of_any_token(
    admin: TestClient, app_factory: AppFactory, plain: TestClient
) -> None:
    """Reach is by path, not by token (ADR 0018)."""
    slug = _create(plain, "Shared")
    other = _bearer(admin, app_factory, ["paths:publish"])
    assert other.get(f"{PATHS}/{slug}").status_code == 200


# --- the three routes and tools together ---------------------------------------------------


def test_tools_list_shows_the_read_tools_to_every_token(
    admin: TestClient, app_factory: AppFactory
) -> None:
    for scopes in (["paths:create"], ["paths:edit"], ["paths:publish"]):
        client = _bearer(admin, app_factory, scopes)
        reply = client.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = {t["name"]: t for t in reply.json()["result"]["tools"]}
        assert set(READ_TOOLS) <= set(tools)
        for name in READ_TOOLS:
            assert tools[name]["annotations"]["readOnlyHint"] is True
        assert "comes_after" in tools["get_path"]["description"]
        assert "`slug`" in tools["get_path"]["description"]
        assert "catalogue order" in tools["list_paths"]["description"]


def test_a_tool_returns_what_the_route_returns(plain: TestClient) -> None:
    slug = _create(plain, "Same data")
    pairs = [
        ("list_owners", {}, OWNERS),
        ("list_paths", {}, PATHS),
        ("get_path", {"slug": slug}, f"{PATHS}/{slug}"),
    ]
    for name, arguments, url in pairs:
        result = _rpc(plain, name, arguments)
        assert result["isError"] is False
        assert result["structuredContent"] == plain.get(url).json(), name


def test_tool_arguments_are_checked(plain: TestClient) -> None:
    bad: list[tuple[str, dict[str, Any]]] = [
        ("list_paths", {"limit": 51}),
        ("list_paths", {"status": "archived"}),
        ("list_owners", {"offset": 10001}),
        ("get_path", {}),
        ("get_path", {"slug": "a", "extra": 1}),
    ]
    for name, arguments in bad:
        result = _rpc(plain, name, arguments)
        assert result["isError"] is True, (name, arguments)
        assert json.loads(result["content"][0]["text"])["code"] == "validation_error"


@pytest.mark.parametrize("url", [OWNERS, PATHS, f"{PATHS}/anything"])
def test_a_switched_off_server_refuses_reads_and_audits_disabled(
    admin: TestClient, plain: TestClient, db_session: Session, url: str
) -> None:
    assert admin.put(SETTING, json={"enabled": False}).status_code == 200
    response = plain.get(url)
    assert (response.status_code, response.json()["code"]) == (403, "ai_paths_disabled")
    assert _calls(db_session)[-1][1] == "disabled"


def test_no_email_or_secret_appears_in_any_read(wide: TestClient) -> None:
    text = "".join(
        wide.get(url).text for url in (OWNERS, f"{PATHS}?limit=50", f"{PATHS}/{HUMAN_PATH}")
    )
    for forbidden in ("@", "email", "password", "hash", "has_account", "account_id", "token"):
        assert forbidden not in text, forbidden


def test_positions_are_read_back_as_set_and_equal_the_editors(
    wide: TestClient, app_factory: AppFactory
) -> None:
    owner = with_csrf(client_for(app_factory()))
    body = {"email": "layla@tadrij.example", "password": get_settings().demo_account_password}
    assert owner.post("/api/auth/sign-in", json=body).status_code == 200
    before = wide.get(f"{PATHS}/{HUMAN_PATH}").json()["topics"]
    assert all(topic["positions"] == [] for topic in before)
    first = before[0]["slug"]
    url = f"{PATHS}/{HUMAN_PATH}/topics/{first}/positions"
    assert wide.put(f"{url}/3", json={"map_x": 30, "map_y": 40}).status_code == 200
    assert wide.put(f"{url}/1", json={"map_x": 10, "map_y": 20}).status_code == 200
    path = wide.get(f"{PATHS}/{HUMAN_PATH}").json()
    wanted = [{"depth": 1, "map_x": 10, "map_y": 20}, {"depth": 3, "map_x": 30, "map_y": 40}]
    assert path["topics"][0]["positions"] == wanted
    assert all(topic["positions"] == [] for topic in path["topics"][1:])
    overview = owner.get(f"/api/owner/paths/{HUMAN_PATH}/editor").json()
    assert [t["positions"] for t in path["topics"]] == [t["positions"] for t in overview["topics"]]
    base = [(t["map_x"], t["map_y"]) for t in path["topics"]]
    assert base == [(t["map_x"], t["map_y"]) for t in overview["topics"]]
    assert all(x is not None and y is not None for x, y in base)
    assert _rpc(wide, "get_path", {"slug": HUMAN_PATH})["structuredContent"] == path
