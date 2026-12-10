"""`POST /api/mcp` (spec feature 4 `ai-mcp`): the stateless MCP server with the tools
`list_fields` and `create_path`, over the same services as the REST routes."""

import json
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.ai_paths.create_schemas import AiPathCreateBody
from app.ai_paths.models import AiPathCall
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
CREATE = "/api/ai/paths"
FIELDS = "/api/ai/fields"
MCP = "/api/mcp"
ERROR_KEYS = {"code", "message", "fields"}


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


def _issue(admin: TestClient) -> dict[str, Any]:
    response = admin.post(TOKENS, json={"label": "Claude", "expires_in_days": 30})
    assert response.status_code == 201, response.text
    issued: dict[str, Any] = response.json()
    return issued


def _bearer(app_factory: AppFactory, secret: str, per_minute: int = 600) -> TestClient:
    client = client_for(app_factory(ai_paths_per_minute=per_minute))
    client.headers["Authorization"] = f"Bearer {secret}"
    return client


@pytest.fixture
def api(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """A model's client: the admin's bearer token, no cookies."""
    return _bearer(app_factory, _issue(admin)["secret"])


def _t(en: str = "Text") -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _payload(title: str = "Intro to Rust", **topic_changes: Any) -> dict[str, Any]:
    level = {
        "summary": _t("Summary"),
        "hours": 5,
        "checklist": [_t("Do it")],
        "resources": [{"kind": "article", "title": _t("Read"), "url": "https://example.com/a"}],
    }
    first = {"ref": "start", "title": _t("Start"), "comes_after": None, "levels": [level]}
    second = {"ref": "next", "title": _t("Next"), "comes_after": "start", "levels": []}
    return {
        "title": _t(title),
        "summary": _t("Learn it"),
        "field": "software",
        "topics": [{**first, **topic_changes}, second],
    }


def _rpc(
    client: TestClient,
    method: str,
    params: dict[str, Any] | None = None,
    request_id: int | str = 1,
    headers: dict[str, str] | None = None,
) -> Any:
    message: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return client.post(MCP, json=message, headers=headers or {})


def _call(client: TestClient, name: str, arguments: dict[str, Any] | None = None) -> Any:
    params: dict[str, Any] = {"name": name}
    if arguments is not None:
        params["arguments"] = arguments
    return _rpc(client, "tools/call", params)


def _calls(db_session: Session) -> list[tuple[str, str]]:
    rows = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id))
    return [(row.tool, row.outcome) for row in rows]


def _path_count(db_session: Session) -> int:
    return db_session.scalar(select(func.count()).select_from(Path)) or 0


@pytest.mark.parametrize(
    ("asked", "answered"),
    [
        ("2025-06-18", "2025-06-18"),
        ("2025-03-26", "2025-03-26"),
        ("2024-11-05", "2025-06-18"),
        ("2099-01-01", "2025-06-18"),
        (None, "2025-06-18"),
    ],
)
def test_initialize_negotiates_the_version_and_opens_no_session(
    api: TestClient, asked: str | None, answered: str
) -> None:
    params = {"capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}
    response = _rpc(api, "initialize", {**params, "protocolVersion": asked} if asked else params)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "mcp-session-id" not in response.headers
    body = response.json()
    assert (body["jsonrpc"], body["id"]) == ("2.0", 1)
    result = body["result"]
    assert result["protocolVersion"] == answered
    assert result["capabilities"] == {"tools": {"listChanged": False}}
    assert result["serverInfo"]["name"] == "tadrij"
    assert "DRAFT" in result["instructions"]


def test_ping_notifications_and_client_responses(api: TestClient) -> None:
    pong = _rpc(api, "ping", request_id="abc").json()
    assert pong == {"jsonrpc": "2.0", "id": "abc", "result": {}}
    for message in (
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1}},
        {"jsonrpc": "2.0", "id": 7, "result": {}},
    ):
        response = api.post(MCP, json=message)
        assert (response.status_code, response.content) == (202, b"")


def test_tools_list_gives_the_tools_with_the_rest_schema(api: TestClient) -> None:
    tools = _rpc(api, "tools/list").json()["result"]["tools"]
    names = [tool["name"] for tool in tools]
    assert len(names) == 17 and names[:5] == [
        "list_fields",
        "list_owners",
        "list_paths",
        "get_path",
        "create_path",
    ]
    create = tools[4]
    assert create["inputSchema"] == AiPathCreateBody.model_json_schema()
    assert tools[0]["inputSchema"]["type"] == "object"
    for text in ("DRAFT", "list_fields", "ar", "comes_after", "https", "isError"):
        assert text in create["description"]
    schema = json.dumps(create["inputSchema"])
    assert "comes_after" in schema and "slug" in schema
    assert api.get(FIELDS).status_code == 200  # same token on the REST side


def test_with_the_switch_off_no_tools_are_listed_but_the_handshake_works(
    api: TestClient, admin: TestClient
) -> None:
    admin.put(SETTING, json={"enabled": False})
    assert _rpc(api, "tools/list").json()["result"] == {"tools": []}
    assert _rpc(api, "initialize", {"protocolVersion": "2025-06-18"}).status_code == 200
    assert _rpc(api, "ping").json()["result"] == {}


def test_create_path_makes_the_same_draft_as_the_rest_route(
    api: TestClient, admin: TestClient, db_session: Session
) -> None:
    rest = api.post(CREATE, json=_payload("Rest path"))
    assert rest.status_code == 201
    response = _call(api, "create_path", _payload("Mcp path"))
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["isError"] is False
    structured = result["structuredContent"]
    assert json.loads(result["content"][0]["text"]) == structured
    assert result["content"][0]["type"] == "text"
    assert set(structured) == set(rest.json())
    assert structured["path"] == {
        "slug": "mcp-path",
        "title": {"ar": "نص Mcp path", "en": "Mcp path"},
        "status": "draft",
    }
    assert structured["editor_url"].endswith("/owner/editor?path=mcp-path")
    assert [t["ref"] for t in structured["topics"]] == ["start", "next"]

    def stored(out: dict[str, Any]) -> Any:
        slug = out["path"]["slug"]
        first = out["topics"][0]["slug"]
        detail = admin.get(f"/api/owner/paths/{slug}/topics/{first}/editor").json()
        editor = admin.get(f"/api/owner/paths/{slug}/editor").json()
        for level in detail["levels"]:
            for resource in level["resources"]:
                del resource["id"]  # ids differ between two creations
        return detail["levels"], [(t["kind"], t["title"]) for t in editor["topics"]]

    assert stored(structured)[0] == stored(rest.json())[0]
    assert stored(structured)[1] == stored(rest.json())[1]
    row = db_session.scalars(select(Path).where(Path.slug == "mcp-path")).one()
    assert row.status == "draft"
    assert _calls(db_session) == [("create_path", "created"), ("create_path", "created")]


def test_list_fields_returns_the_fields(api: TestClient, db_session: Session) -> None:
    result = _call(api, "list_fields").json()["result"]
    assert result["isError"] is False
    assert result["structuredContent"] == api.get(FIELDS).json()
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
    assert _calls(db_session)[0] == ("list_fields", "listed")
    refused = _call(api, "list_fields", {"limit": 5}).json()["result"]
    assert refused["isError"] is True
    assert _calls(db_session)[-1] == ("list_fields", "rejected")


def test_a_refusal_is_a_result_with_is_error_and_the_rest_keys(
    api: TestClient, db_session: Session
) -> None:
    bad = _payload()
    bad["topics"][0]["levels"][0]["resources"][0]["url"] = "http://example.com/a"
    before = _path_count(db_session)
    response = _call(api, "create_path", bad)
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["isError"] is True
    assert "structuredContent" not in result
    error = json.loads(result["content"][0]["text"])
    assert set(error) == ERROR_KEYS
    assert error["code"] == "invalid_url"
    assert error["fields"] == {"topics.0.levels.0.resources.0.url": "invalid_url"}
    assert "Nothing was created" in error["message"]
    assert _path_count(db_session) == before
    assert _calls(db_session) == [("create_path", "rejected")]


def test_a_shape_error_names_the_position_and_is_audited(
    api: TestClient, db_session: Session
) -> None:
    bad = _payload()
    del bad["title"]["en"]
    bad["topics"][1]["colour"] = "red"
    error = json.loads(_call(api, "create_path", bad).json()["result"]["content"][0]["text"])
    assert error["code"] == "validation_error"
    assert error["fields"]["title.en"] == "missing"
    assert "topics.1.colour" in error["fields"]
    missing = json.loads(_call(api, "create_path").json()["result"]["content"][0]["text"])
    assert missing["fields"]["title"] == "missing"
    assert _calls(db_session) == [("create_path", "rejected")] * 2


def test_a_level_without_a_checklist_is_created_and_the_schema_does_not_require_it(
    api: TestClient,
) -> None:
    body = _payload()
    del body["topics"][0]["levels"][0]["checklist"]
    result = _call(api, "create_path", body).json()["result"]
    assert result["isError"] is False
    level = AiPathCreateBody.model_json_schema()["$defs"]["AiLevelBody"]
    assert "checklist" not in level["required"]


def test_a_structure_error_from_the_service_is_a_tool_error_too(api: TestClient) -> None:
    bad = _payload(comes_after="ghost")
    error = json.loads(_call(api, "create_path", bad).json()["result"]["content"][0]["text"])
    assert error["code"] == "unknown_ref"
    assert error["fields"] == {"topics.0.comes_after": "unknown_ref"}


def test_protocol_errors_are_json_rpc_errors(api: TestClient) -> None:
    unknown_tool = _call(api, "delete_path", {})
    assert unknown_tool.status_code == 200
    assert unknown_tool.json()["error"]["code"] == -32602
    assert unknown_tool.json()["id"] == 1
    assert _rpc(api, "resources/list").json()["error"]["code"] == -32601
    assert _rpc(api, "tools/call", {"arguments": {}}).json()["error"]["code"] == -32602
    assert (
        _rpc(api, "tools/call", {"name": "list_fields", "arguments": []}).json()["error"]["code"]
        == -32602
    )
    assert _rpc(api, "tools/list", None).status_code == 200
    odd = api.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "ping", "params": [1]})
    assert odd.json()["error"]["code"] == -32602


@pytest.mark.parametrize(
    ("content", "code"),
    [
        (b"{not json", -32700),
        (b"", -32700),
        (b"\xff\xfe", -32700),
        (b"[]", -32600),
        (b'[{"jsonrpc":"2.0","id":1,"method":"ping"}]', -32600),
        (b'{"id":1,"method":"ping"}', -32600),
        (b'{"jsonrpc":"1.0","id":1,"method":"ping"}', -32600),
        (b'"ping"', -32600),
        (b'{"jsonrpc":"2.0","id":true,"method":"ping"}', -32600),
        (b'{"jsonrpc":"2.0","id":1,"method":5}', -32600),
        (b'{"jsonrpc":"2.0","id":1}', -32600),
    ],
)
def test_unreadable_messages_are_400_json_rpc_errors(
    api: TestClient, content: bytes, code: int
) -> None:
    response = api.post(MCP, content=content, headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == code
    assert response.json()["jsonrpc"] == "2.0"


def test_an_unsupported_protocol_header_is_400_but_initialize_may_carry_one(
    api: TestClient,
) -> None:
    assert _rpc(api, "ping", headers={"MCP-Protocol-Version": "2025-06-18"}).status_code == 200
    assert _rpc(api, "ping", headers={"MCP-Protocol-Version": "1999-01-01"}).status_code == 400
    assert (
        _rpc(api, "initialize", {}, headers={"MCP-Protocol-Version": "2099-01-01"}).status_code
        == 200
    )


def test_a_body_over_the_limit_is_413(api: TestClient) -> None:
    huge = {"jsonrpc": "2.0", "id": 1, "method": "ping", "params": {"pad": "x" * 1_100_000}}
    response = api.post(MCP, json=huge)
    assert (response.status_code, response.json()["code"]) == (413, "payload_too_large")


def test_with_the_switch_off_tools_call_is_403_and_audited(
    api: TestClient, admin: TestClient, db_session: Session
) -> None:
    admin.put(SETTING, json={"enabled": False})
    before = _path_count(db_session)
    response = _call(api, "create_path", _payload())
    assert (response.status_code, response.json()["code"]) == (403, "ai_paths_disabled")
    assert set(response.json()) == ERROR_KEYS
    assert _call(api, "list_fields").status_code == 403
    assert _call(api, "no_such_tool").status_code == 403
    assert _path_count(db_session) == before
    assert _calls(db_session) == [("create_path", "disabled"), ("list_fields", "disabled")]


def _assert_invalid(response: Any) -> None:
    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_every_other_credential_is_one_generic_401(
    admin: TestClient, app_factory: AppFactory
) -> None:
    issued = _issue(admin)
    secret = issued["secret"]
    _assert_invalid(_rpc(client_for(app_factory()), "ping"))
    _assert_invalid(_rpc(admin, "ping"))  # a session cookie alone
    bare = client_for(app_factory())
    _assert_invalid(_rpc(bare, "ping", headers={"Authorization": f"Bearer {secret}x"}))
    api = _bearer(app_factory, secret)
    assert _rpc(api, "ping").status_code == 200
    assert admin.delete(f"{TOKENS}/{issued['token']['id']}").status_code == 204
    _assert_invalid(_rpc(api, "ping"))
    _assert_invalid(_call(api, "list_fields"))


def test_the_rate_limit_is_shared_with_the_rest_routes(
    admin: TestClient, app_factory: AppFactory
) -> None:
    api = _bearer(app_factory, _issue(admin)["secret"], per_minute=3)
    assert api.get(FIELDS).status_code == 200
    assert _rpc(api, "ping").status_code == 200
    assert _call(api, "list_fields").status_code == 200
    limited = _rpc(api, "ping")
    assert (limited.status_code, limited.json()["code"]) == (429, "rate_limited")
    assert api.get(FIELDS).status_code == 429


def test_get_is_405_with_allow_post(api: TestClient, app_factory: AppFactory) -> None:
    for client in (api, client_for(app_factory())):
        response = client.get(MCP)
        assert response.status_code == 405
        assert response.headers["Allow"] == "POST"
        assert response.json()["code"] == "method_not_allowed"


def test_the_origin_must_be_configured_or_the_public_base_url(api: TestClient) -> None:
    allowed = api.app.state.settings.cors_origins[0]  # type: ignore[attr-defined]
    public = api.app.state.settings.public_base_url.rstrip("/")  # type: ignore[attr-defined]
    assert _rpc(api, "ping").status_code == 200  # no Origin
    assert _rpc(api, "ping", headers={"Origin": allowed}).status_code == 200
    assert _rpc(api, "ping", headers={"Origin": public}).status_code == 200
    own_host = str(api.base_url).rstrip("/")  # the request's own Host is not an allowed origin
    assert _rpc(api, "ping", headers={"Origin": own_host}).status_code == 403
    evil = _rpc(api, "ping", headers={"Origin": "https://evil.example"})
    assert (evil.status_code, evil.json()["code"]) == (403, "forbidden_origin")
    assert _rpc(api, "ping", headers={"Origin": "null"}).status_code == 403
