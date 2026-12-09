"""Token scopes, path reach, audited writes and the write limit (spec feature 3 `ai-scopes`,
ADR 0018), through the HTTP API and, for reach and the audit seam, the services."""

import re
from collections.abc import Iterator
from typing import Any, get_args

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select, text
from sqlalchemy.orm import Session

from app.ai_paths import audit, create_service, mcp_tools, scopes
from app.ai_paths.auth import AiCaller
from app.ai_paths.create_schemas import AiPathCreateBody
from app.ai_paths.models import (
    CALL_OUTCOMES,
    CALL_TOOLS,
    TOKEN_SCOPES,
    AiCreatedPathRecord,
    AiPathCall,
    AiToken,
    Scope,
)
from app.auth.models import Account
from app.core.discovery import discover_routers
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
CREATE = "/api/ai/paths"
FIELDS = "/api/ai/fields"
MCP = "/api/mcp"
READ_TOOLS = ["list_fields", "list_paths", "get_path"]
CONTENT_TOOLS = [
    "create_topic",
    "update_topic",
    "delete_topic",
    "put_level",
    "delete_level",
    "put_position",
    "create_resource",
    "replace_resource",
    "delete_resource",
]
ALL_SCOPES: list[Scope] = ["paths:create", "paths:edit", "paths:publish", "paths:all"]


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


def _issue(admin: TestClient, scopes_: list[Scope] | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"label": "Claude", "expires_in_days": 30}
    if scopes_ is not None:
        body["scopes"] = scopes_
    response = admin.post(TOKENS, json=body)
    assert response.status_code == 201, response.text
    issued: dict[str, Any] = response.json()
    return issued


def _bearer(app_factory: AppFactory, secret: str, **settings: Any) -> TestClient:
    settings.setdefault("ai_paths_per_minute", 600)
    client = client_for(app_factory(**settings))
    client.headers["Authorization"] = f"Bearer {secret}"
    return client


def _client(
    admin: TestClient, app_factory: AppFactory, scopes_: list[Scope] | None, **settings: Any
) -> TestClient:
    return _bearer(app_factory, _issue(admin, scopes_)["secret"], **settings)


def _t(en: str = "Text") -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _payload(title: str = "Intro to Rust") -> dict[str, Any]:
    first: dict[str, Any] = {
        "ref": "start",
        "title": _t("Start"),
        "comes_after": None,
        "levels": [],
    }
    return {"title": _t(title), "summary": _t("Learn it"), "field": "software", "topics": [first]}


def _rpc(client: TestClient, method: str, params: dict[str, Any] | None = None) -> Any:
    message: dict[str, Any] = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        message["params"] = params
    return client.post(MCP, json=message)


def _call(client: TestClient, name: str, arguments: dict[str, Any] | None = None) -> Any:
    return _rpc(client, "tools/call", {"name": name, "arguments": arguments or {}})


def _calls(db_session: Session) -> list[tuple[str, str]]:
    rows = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id))
    return [(row.tool, row.outcome) for row in rows]


# --- the table and the schema agree -------------------------------------------------------


def test_every_tool_and_every_ai_route_has_a_scope_row() -> None:
    """A new tool or route without a row in `TOOL_SCOPE` fails here (deny by default)."""
    assert set(mcp_tools.TOOLS) <= set(scopes.TOOL_SCOPE)
    guarded: set[str] = set()
    ai_routes = []
    for router in discover_routers():
        for route in router.routes:
            if not (isinstance(route, APIRoute) and route.path.startswith("/ai/")):
                continue
            ai_routes.append(route.path)
            tools = {
                dep.call.tool
                for dep in route.dependant.dependencies
                if isinstance(dep.call, scopes.ScopeGuard)
            }
            assert len(tools) == 1, f"{route.path} has no scope guard"
            guarded |= tools
    assert ai_routes
    assert guarded <= set(scopes.TOOL_SCOPE)


def test_the_literals_the_table_and_the_database_checks_agree(db_session: Session) -> None:
    """`audit.Tool` and `Outcome`, the model tuples, the scope table and the checks are one list."""
    # `list_owners` was removed as a tool but stays valid so old audit rows still hold and render.
    assert set(get_args(audit.Tool)) == set(CALL_TOOLS) == set(scopes.TOOL_SCOPE) | {"list_owners"}
    assert set(get_args(audit.Outcome)) == set(CALL_OUTCOMES)
    assert set(TOKEN_SCOPES) == set(get_args(Scope))
    definitions: dict[str, str] = dict(
        db_session.execute(
            text(
                "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "
                "WHERE conrelid IN ('ai_path_call'::regclass, 'ai_token'::regclass)"
            )
        ).all()
    )
    for name, expected in (
        ("ck_ai_path_call_tool_known", CALL_TOOLS),
        ("ck_ai_path_call_outcome_known", CALL_OUTCOMES),
        ("ck_ai_token_scopes_known", TOKEN_SCOPES),
    ):
        assert set(re.findall(r"'([a-z_:]+)'", definitions[name])) == set(expected), name


# --- authentication order and scope per route and tool -----------------------------------


def test_a_create_only_token_creates_and_lists_only_what_it_may(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    api = _client(admin, app_factory, None)
    assert api.get(FIELDS).status_code == 200
    created = api.post(CREATE, json=_payload())
    assert created.status_code == 201, created.text
    names = [t["name"] for t in _rpc(api, "tools/list").json()["result"]["tools"]]
    assert names == [*READ_TOOLS, "create_path"]
    assert _calls(db_session) == [("list_fields", "listed"), ("create_path", "created")]


@pytest.mark.parametrize(
    ("held", "may_create"),
    [
        (["paths:create"], True),
        (["paths:edit"], False),
        (["paths:publish"], False),
        (["paths:edit", "paths:all"], False),
        (["paths:create", "paths:publish"], True),
        (ALL_SCOPES, True),
    ],
)
def test_create_path_needs_the_create_scope_on_rest_and_mcp(
    admin: TestClient,
    app_factory: AppFactory,
    db_session: Session,
    held: list[Scope],
    may_create: bool,
) -> None:
    api = _client(admin, app_factory, held)
    rest = api.post(CREATE, json=_payload())
    mcp = _call(api, "create_path", _payload("Other"))
    if may_create:
        assert rest.status_code == 201 and mcp.status_code == 200
        assert mcp.json()["result"]["isError"] is False
        assert _calls(db_session) == [("create_path", "created")] * 2
        return
    for response in (rest, mcp):
        body = response.json()
        assert (response.status_code, body["code"]) == (403, "insufficient_scope")
        assert "paths:create" in body["message"] and set(body) == {"code", "message", "fields"}
    assert _calls(db_session) == [("create_path", "denied")] * 2
    assert db_session.scalar(select(AiCreatedPathRecord.path_id)) is None


@pytest.mark.parametrize(
    "held", [["paths:create"], ["paths:edit"], ["paths:publish"], ALL_SCOPES[1:]]
)
def test_reads_need_any_valid_token_and_tools_list_shows_the_allowed_tools(
    admin: TestClient, app_factory: AppFactory, held: list[Scope]
) -> None:
    api = _client(admin, app_factory, held)
    assert api.get(FIELDS).status_code == 200
    assert _call(api, "list_fields").json()["result"]["isError"] is False
    names = [t["name"] for t in _rpc(api, "tools/list").json()["result"]["tools"]]
    expected = [
        *READ_TOOLS,
        *(["create_path"] if "paths:create" in held else []),
        *(["update_path", "set_path_links"] if "paths:edit" in held else []),
        *(CONTENT_TOOLS if "paths:edit" in held else []),
        *(["set_path_status"] if "paths:publish" in held else []),
    ]
    assert names == expected


def test_an_unknown_tool_and_a_tool_outside_the_registry_stay_protocol_errors(
    admin: TestClient, app_factory: AppFactory
) -> None:
    """A tool name outside the registry is a protocol error, whatever the token holds."""
    api = _client(admin, app_factory, ALL_SCOPES)
    reply = _call(api, "delete_path", {"slug": "x"}).json()
    assert reply["error"]["code"] == -32602


def test_the_order_is_401_then_429_then_switch_then_scope(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    secret = _issue(admin, ["paths:edit"])["secret"]
    bad = _bearer(app_factory, "tdj_nope")
    assert (bad.post(CREATE, json={}).status_code, bad.post(MCP, json={}).status_code) == (401, 401)
    # 429 before the switch and the scope: the second call is over the all-calls limit of 1.
    limited = _bearer(app_factory, secret, ai_paths_per_minute=1)
    assert limited.post(CREATE, json=_payload()).status_code == 403
    assert limited.post(CREATE, json=_payload()).json()["code"] == "rate_limited"
    # switch off beats scope: the audit says `disabled`, not `denied`.
    assert admin.put(SETTING, json={"enabled": False}).status_code == 200
    api = _bearer(app_factory, secret)
    off = api.post(CREATE, json=_payload())
    assert (off.status_code, off.json()["code"]) == (403, "ai_paths_disabled")
    assert _calls(db_session)[-1] == ("create_path", "disabled")
    off_mcp = _call(api, "create_path", _payload())
    assert (off_mcp.status_code, off_mcp.json()["code"]) == (403, "ai_paths_disabled")


def test_a_de_admined_issuer_still_loses_every_scope(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    api = _client(admin, app_factory, ALL_SCOPES)
    assert api.get(FIELDS).status_code == 200
    muna = db_session.scalars(select(Account).where(Account.email == "muna@tadrij.example")).one()
    db_session.execute(
        text("DELETE FROM account_role WHERE account_id = :a AND role = 'admin'"), {"a": muna.id}
    )
    response = api.post(CREATE, json=_payload())
    assert (response.status_code, response.json()["code"]) == (401, "invalid_token")


# --- the write limit ----------------------------------------------------------------------


def test_the_write_limit_counts_writes_of_one_token_over_rest_and_mcp(
    admin: TestClient, app_factory: AppFactory
) -> None:
    api = _client(admin, app_factory, ["paths:create"], ai_paths_writes_per_minute=2)
    other = _client(admin, app_factory, ["paths:create"], ai_paths_writes_per_minute=2)
    assert api.post(CREATE, json=_payload("One")).status_code == 201
    assert _call(api, "create_path", _payload("Two")).status_code == 200
    third = api.post(CREATE, json=_payload("Three"))
    assert (third.status_code, third.json()["code"]) == (429, "rate_limited")
    assert int(third.headers["Retry-After"]) >= 1
    mcp = _call(api, "create_path", _payload("Four"))
    assert (mcp.status_code, mcp.json()["code"]) == (429, "rate_limited")
    assert api.get(FIELDS).status_code == 200 and _call(api, "list_fields").status_code == 200
    assert other.post(CREATE, json=_payload("Other")).status_code == 201


def test_a_refused_write_counts_and_a_denied_one_does_not(
    admin: TestClient, app_factory: AppFactory
) -> None:
    denied = _client(admin, app_factory, ["paths:edit"], ai_paths_writes_per_minute=1)
    codes = {denied.post(CREATE, json=_payload()).json()["code"] for _ in range(3)}
    assert codes == {"insufficient_scope"}
    api = _client(admin, app_factory, ["paths:create"], ai_paths_writes_per_minute=1)
    assert api.post(CREATE, json={"title": 1}).status_code == 422
    assert api.post(CREATE, json=_payload()).status_code == 429


def test_the_write_limit_setting_is_one_to_six_hundred() -> None:
    from pydantic import ValidationError

    from tests.conftest import make_settings

    assert make_settings().ai_paths_writes_per_minute == 30
    assert make_settings(ai_paths_writes_per_minute=600).ai_paths_writes_per_minute == 600
    for bad in (0, 601):
        with pytest.raises(ValidationError):
            make_settings(ai_paths_writes_per_minute=bad)


# --- create_path, reach and the audited write --------------------------------------------


def _caller(db_session: Session, admin: TestClient, held: list[Scope]) -> AiCaller:
    issued = _issue(admin, held)["token"]
    token = db_session.get(AiToken, issued["id"])
    assert token is not None
    return AiCaller(token.id, token.admin_account_id, frozenset(held))


def test_create_path_records_its_reach_and_the_status_pair(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    api = _client(admin, app_factory, None)
    slug = api.post(CREATE, json=_payload()).json()["path"]["slug"]
    path = db_session.scalars(select(Path).where(Path.slug == slug)).one()
    record = db_session.scalars(select(AiCreatedPathRecord)).one()
    assert (record.path_id, record.token_id) == (
        path.id,
        db_session.scalars(select(AiToken.id)).one(),
    )
    call = db_session.scalars(select(AiPathCall).where(AiPathCall.tool == "create_path")).one()
    assert (call.outcome, call.path_id) == ("created", path.id)
    assert (call.status_before, call.status_after, call.target) == (None, "draft", None)


def test_a_rejected_create_leaves_no_reach_row_and_is_audited(
    admin: TestClient, db_session: Session
) -> None:
    caller = _caller(db_session, admin, ["paths:create"])
    body = AiPathCreateBody.model_validate(_payload())
    body.topics[0].comes_after = "ghost"
    with pytest.raises(ApiError) as refused:
        create_service.create_path(db_session, caller, body, "https://example.test")
    assert refused.value.code == "unknown_ref"
    assert _calls(db_session) == [("create_path", "rejected")]
    assert db_session.scalar(select(AiCreatedPathRecord.path_id)) is None
    assert db_session.scalars(select(Path).where(Path.title_en == "Intro to Rust")).first() is None


def test_audited_write_audits_a_change_with_the_status_pair_and_a_refusal_after_rollback(
    admin: TestClient, db_session: Session
) -> None:
    caller = _caller(db_session, admin, ALL_SCOPES)
    path = db_session.scalars(select(Path).where(Path.status == "live")).first()
    assert path is not None

    def go_draft() -> str:
        db_session.execute(text("UPDATE paths SET status = 'draft' WHERE id = :i"), {"i": path.id})
        return "done"

    def refuse() -> None:
        db_session.execute(text("UPDATE paths SET status = 'live' WHERE id = :i"), {"i": path.id})
        raise ApiError(409, "path_incomplete", "Not ready.")

    result = scopes.audited_write(
        db_session, caller, "set_path_status", path.id, "status", go_draft
    )
    assert result == "done"
    with pytest.raises(ApiError):
        scopes.audited_write(db_session, caller, "set_path_status", path.id, "status", refuse)
    rows = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id)).all()
    assert [(r.outcome, r.path_id, r.target) for r in rows] == [
        ("changed", path.id, "status"),
        ("rejected", path.id, "status"),
    ]
    assert (rows[0].status_before, rows[0].status_after) == ("live", "draft")
    assert (rows[1].status_before, rows[1].status_after) == ("draft", None)
    assert db_session.scalar(select(Path.status).where(Path.id == path.id)) == "draft"


def test_an_edit_tool_audits_no_status_pair(admin: TestClient, db_session: Session) -> None:
    caller = _caller(db_session, admin, ["paths:edit"])
    path_id = db_session.scalars(select(Path.id)).first()
    scopes.audited_write(db_session, caller, "create_topic", path_id, "topic:x", lambda: None)
    call = db_session.scalars(select(AiPathCall)).one()
    assert (call.outcome, call.status_before, call.status_after) == ("changed", None, None)


def test_reach_is_ai_created_paths_unless_the_all_scope(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    api = _client(admin, app_factory, None)
    mine = api.post(CREATE, json=_payload()).json()["path"]["slug"]
    narrow = _caller(db_session, admin, ["paths:edit"])
    wide = _caller(db_session, admin, ["paths:edit", "paths:all"])
    person = db_session.scalars(select(Path).where(Path.slug != mine)).first()
    assert person is not None
    mine_id = db_session.scalars(select(Path.id).where(Path.slug == mine)).one()
    # Any AI token reaches any AI-created path (reach is by path, not by token).
    assert scopes.reach(db_session, narrow, mine) == mine_id
    assert scopes.reach(db_session, wide, mine) == mine_id
    assert scopes.reach(db_session, wide, person.slug) == person.id
    refusals = []
    for slug in (person.slug, "no-such-path", "Bad Slug!", "x" * 65, ""):
        with pytest.raises(ApiError) as refused:
            scopes.reach(db_session, narrow, slug)
        refusals.append((refused.value.status, refused.value.code, refused.value.message))
    assert len(set(refusals)) == 1 and refusals[0][:2] == (404, "path_not_found")
    with pytest.raises(ApiError) as unknown:
        scopes.reach(db_session, wide, "no-such-path")
    assert (unknown.value.status, unknown.value.code, unknown.value.message) == refusals[0]


def test_audit_rows_hold_ids_and_words_only(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    api = _client(admin, app_factory, None)
    api.post(CREATE, json=_payload("Secret Title Words"))
    dump = str(db_session.execute(text("SELECT * FROM ai_path_call")).all())
    assert "Secret Title" not in dump
    long_target = "t" * 200
    token_id = db_session.scalars(select(AiToken.id)).one()
    audit.record_call(db_session, token_id, "create_topic", "changed", target=long_target)
    assert (
        db_session.scalars(select(AiPathCall.target).order_by(AiPathCall.id.desc())).first()
        == "t" * 120
    )
