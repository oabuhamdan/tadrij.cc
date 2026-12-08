"""`PATCH /api/ai/paths/{slug}` and `PUT /api/ai/paths/{slug}/links` and the MCP tools
`update_path` and `set_path_links` (spec feature 6 `ai-edit-path`, ADR 0018): the admin screen's
and the editor's rules, scope and reach, the audit, and REST and MCP giving the same answer."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
PATHS = "/api/ai/paths"
ADMIN_PATHS = "/api/admin/paths"
MCP = "/api/mcp"
HUMAN_PATH = "web-development"  # live, owned by layla, made by people
FULL = {
    "title": {"ar": "عنوان جديد", "en": "A new title"},
    "summary": {"ar": "ملخص جديد", "en": "A new summary"},
    "field": "data",
    "audience": "advanced",
    "hours": {"essentials": 10, "practitioner": 20, "mastery": 30},
    "cover_url": "covers/new.webp",
    "reviewed_on": "2026-10-01",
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


def _bearer(
    admin: TestClient, app_factory: AppFactory, scopes: list[str], **settings: Any
) -> TestClient:
    issued = admin.post(TOKENS, json={"label": "Claude", "expires_in_days": 30, "scopes": scopes})
    assert issued.status_code == 201, issued.text
    settings.setdefault("ai_paths_per_minute", 600)
    client = client_for(app_factory(**settings))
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


def _new_path(client: TestClient, title: str = "Intro to Rust") -> str:
    first: dict[str, Any] = {
        "ref": "start",
        "title": _t("Start"),
        "comes_after": None,
        "levels": [],
    }
    body = {"title": _t(title), "summary": _t("Learn it"), "field": "software", "topics": [first]}
    response = client.post(PATHS, json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["path"]["slug"])


def _trainers(admin: TestClient) -> list[str]:
    options = admin.get(f"{ADMIN_PATHS}/owner-options", params={"limit": 100}).json()["items"]
    return [str(option["slug"]) for option in options]


def _rpc(client: TestClient, name: str, arguments: dict[str, Any]) -> Any:
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }
    return client.post(MCP, json=message).json()["result"]


def _calls(db_session: Session) -> list[tuple[str, str, str | None]]:
    """The audited writes so far (reads are left out), oldest first."""
    rows = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id))
    return [(r.tool, r.outcome, r.target) for r in rows if r.tool.startswith(("update_", "set_"))]


def test_every_field_is_stored_and_read_back_everywhere(
    editor: TestClient, admin: TestClient, db_session: Session
) -> None:
    slug = _new_path(editor)
    owner, backup = _trainers(admin)[:2]
    body = {**FULL, "owner": owner, "backup_owner": backup}
    response = editor.patch(f"{PATHS}/{slug}", json=body)
    assert response.status_code == 200, response.text
    read = editor.get(f"{PATHS}/{slug}").json()
    assert read["slug"] == slug  # the slug does not follow the title
    assert read["title"] == FULL["title"] and read["summary"] == FULL["summary"]
    assert (read["field"]["slug"], read["audience"], read["hours"]) == (
        "data",
        "advanced",
        FULL["hours"],
    )
    assert read["cover_url"].endswith("covers/new.webp")
    assert (read["owner"]["slug"], read["backup_owner"]["slug"]) == (owner, backup)
    assert read["last_reviewed_on"] == "2026-10-01"
    assert {key: read[key] for key in response.json()} == response.json()
    row = next(
        r
        for r in admin.get(ADMIN_PATHS, params={"limit": 100}).json()["items"]
        if r["slug"] == slug
    )
    assert row["title"] == FULL["title"] and row["owner"]["slug"] == owner
    assert row["status"] == "draft"
    cleared = editor.patch(f"{PATHS}/{slug}", json={"cover_url": None, "backup_owner": None})
    assert cleared.json()["cover_url"] is None and cleared.json()["backup_owner"] is None
    last = _calls(db_session)[-1]
    assert last == ("update_path", "changed", "backup_owner,cover_url")


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"status": "live"},
        {"nonsense": 1},
        {"title": None},
        {"summary": None},
        {"field": None},
        {"audience": None},
        {"hours": None},
        {"reviewed_on": None},
        {"title": {"ar": "x", "en": "y" * 121}},
        {"summary": {"ar": "", "en": "y"}},
        {"audience": "expert"},
        {"cover_url": "http://example.com/a.png"},
        {"cover_url": "https://evil.example.org/a.png"},
    ],
)
def test_a_wrong_shape_is_422_and_changes_nothing(editor: TestClient, body: dict[str, Any]) -> None:
    slug = _new_path(editor)
    before = editor.get(f"{PATHS}/{slug}").json()
    response = editor.patch(f"{PATHS}/{slug}", json=body)
    assert response.status_code == 422, response.text
    assert editor.get(f"{PATHS}/{slug}").json() == before


@pytest.mark.parametrize(
    ("body", "status", "code", "key"),
    [
        (
            {"hours": {"essentials": 9, "practitioner": 3, "mastery": 20}},
            422,
            "invalid_hours",
            "hours",
        ),
        (
            {"hours": {"essentials": 1, "practitioner": 3, "mastery": 2001}},
            422,
            "invalid_hours",
            "hours",
        ),
        (
            {"hours": {"essentials": 0, "practitioner": 3, "mastery": 20}},
            422,
            "invalid_hours",
            "hours",
        ),
        ({"reviewed_on": "2019-12-31"}, 422, "invalid_review_date", "reviewed_on"),
        ({"reviewed_on": "2026-10-21"}, 422, "invalid_review_date", "reviewed_on"),
        ({"field": "no-such-field"}, 422, "validation_error", "field"),
        ({"owner": "no-such-trainer"}, 404, "trainer_not_found", "owner"),
        ({"backup_owner": "no-such-trainer"}, 404, "trainer_not_found", "owner"),
    ],
)
def test_the_admin_screens_rules_refuse_and_audit_rejected(
    editor: TestClient,
    db_session: Session,
    body: dict[str, Any],
    status: int,
    code: str,
    key: str,
) -> None:
    slug = _new_path(editor)
    before = editor.get(f"{PATHS}/{slug}").json()
    response = editor.patch(f"{PATHS}/{slug}", json=body)
    assert (response.status_code, response.json()["code"]) == (status, code), response.text
    assert key in response.json()["fields"]
    assert editor.get(f"{PATHS}/{slug}").json() == before
    assert _calls(db_session)[-1][:2] == ("update_path", "rejected")


def test_owner_rules_and_boundary_hours(editor: TestClient, admin: TestClient) -> None:
    slug = _new_path(editor)
    owner, backup = _trainers(admin)[:2]
    alone = editor.patch(f"{PATHS}/{slug}", json={"backup_owner": backup, "owner": None})
    assert (alone.status_code, alone.json()["code"]) == (422, "backup_without_owner")
    same = editor.patch(f"{PATHS}/{slug}", json={"owner": owner, "backup_owner": owner})
    assert (same.status_code, same.json()["code"]) == (422, "backup_same_as_owner")
    edge = {"essentials": 1, "practitioner": 1, "mastery": 2000}
    assert editor.patch(f"{PATHS}/{slug}", json={"hours": edge}).status_code == 200


def test_a_live_path_cannot_lose_its_owner(wide: TestClient) -> None:
    before = wide.get(f"{PATHS}/{HUMAN_PATH}").json()
    response = wide.patch(f"{PATHS}/{HUMAN_PATH}", json={"owner": None, "backup_owner": None})
    assert (response.status_code, response.json()["code"]) == (409, "path_incomplete")
    assert wide.get(f"{PATHS}/{HUMAN_PATH}").json() == before
    retitled = wide.patch(f"{PATHS}/{HUMAN_PATH}", json={"title": _t("Web")})
    assert retitled.status_code == 200 and retitled.json()["status"] == "live"


LINKS = [
    {"kind": "github", "label": _t("Code"), "url": "https://github.com/tadrij/rust"},
    {"kind": "link", "label": _t("Blog"), "url": "https://example.com/blog"},
]


def test_links_are_replaced_in_order_and_cleared(editor: TestClient, db_session: Session) -> None:
    slug = _new_path(editor)
    done = editor.put(f"{PATHS}/{slug}/links", json={"links": LINKS})
    assert done.status_code == 200, done.text
    assert done.json() == {"links": LINKS}
    assert editor.get(f"{PATHS}/{slug}").json()["links"] == LINKS
    swapped = editor.put(f"{PATHS}/{slug}/links", json={"links": LINKS[::-1]})
    assert swapped.json()["links"] == LINKS[::-1]
    assert editor.put(f"{PATHS}/{slug}/links", json={"links": []}).json() == {"links": []}
    assert _calls(db_session)[-1] == ("set_path_links", "changed", "links")


@pytest.mark.parametrize(
    ("links", "code", "key"),
    [
        ([{**LINKS[1], "url": "http://example.com/x"}], "invalid_url", "links.0.url"),
        (
            [LINKS[0], {**LINKS[0], "url": "https://example.com/x"}],
            "link_host_mismatch",
            "links.1.url",
        ),
    ],
)
def test_bad_links_keep_the_old_ones(
    editor: TestClient, db_session: Session, links: list[dict[str, Any]], code: str, key: str
) -> None:
    slug = _new_path(editor)
    editor.put(f"{PATHS}/{slug}/links", json={"links": LINKS})
    response = editor.put(f"{PATHS}/{slug}/links", json={"links": links})
    assert (response.status_code, response.json()["code"]) == (422, code)
    assert list(response.json()["fields"]) == [key]
    assert editor.get(f"{PATHS}/{slug}").json()["links"] == LINKS
    assert _calls(db_session)[-1][:2] == ("set_path_links", "rejected")


def test_eleven_links_are_422(editor: TestClient) -> None:
    slug = _new_path(editor)
    response = editor.put(f"{PATHS}/{slug}/links", json={"links": [LINKS[1]] * 11})
    assert response.status_code == 422


def test_scope_and_reach(
    admin: TestClient,
    app_factory: AppFactory,
    editor: TestClient,
    wide: TestClient,
    db_session: Session,
) -> None:
    slug = _new_path(editor)
    create_only = _bearer(admin, app_factory, ["paths:create"])
    attempts = (
        create_only.patch(f"{PATHS}/{slug}", json={"audience": "beginner"}),
        create_only.put(f"{PATHS}/{slug}/links", json={"links": []}),
    )
    for denied in attempts:
        assert (denied.status_code, denied.json()["code"]) == (403, "insufficient_scope")
    assert [c[:2] for c in _calls(db_session)[-2:]] == [
        ("update_path", "denied"),
        ("set_path_links", "denied"),
    ]
    out = editor.patch(f"{PATHS}/{HUMAN_PATH}", json={"audience": "beginner"})
    assert (out.status_code, out.json()["code"]) == (404, "path_not_found")
    assert editor.put(f"{PATHS}/{HUMAN_PATH}/links", json={"links": []}).status_code == 404
    assert editor.patch(f"{PATHS}/Bad Slug!", json={"audience": "beginner"}).status_code == 404
    ok = wide.patch(f"{PATHS}/{HUMAN_PATH}", json={"audience": "beginner"})
    assert ok.status_code == 200 and ok.json()["audience"] == "beginner"
    path = db_session.scalars(select(Path).where(Path.slug == HUMAN_PATH)).one()
    last = db_session.scalars(select(AiPathCall).order_by(AiPathCall.id.desc())).first()
    assert last is not None and (last.outcome, last.path_id, last.target) == (
        "changed",
        path.id,
        "audience",
    )


def test_switch_off_and_write_limit(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    limited = _bearer(admin, app_factory, ["paths:create", "paths:edit"], ai_paths_per_minute=2)
    slug = _new_path(limited)
    assert limited.patch(f"{PATHS}/{slug}", json={"audience": "beginner"}).status_code == 200
    again = limited.patch(f"{PATHS}/{slug}", json={"audience": "advanced"})
    assert (again.status_code, again.json()["code"]) == (429, "rate_limited")
    free = _bearer(admin, app_factory, ["paths:edit", "paths:all"])
    assert admin.put(SETTING, json={"enabled": False}).status_code == 200
    off = free.put(f"{PATHS}/{HUMAN_PATH}/links", json={"links": []})
    assert (off.status_code, off.json()["code"]) == (403, "ai_paths_disabled")


def test_mcp_lists_the_tools_for_edit_tokens_only(
    admin: TestClient, app_factory: AppFactory, editor: TestClient
) -> None:
    def names(client: TestClient) -> list[str]:
        reply = client.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        return [tool["name"] for tool in reply.json()["result"]["tools"]]

    assert {"update_path", "set_path_links"} <= set(names(editor))
    create_only = _bearer(admin, app_factory, ["paths:create"])
    assert not {"update_path", "set_path_links"} & set(names(create_only))
    denied = _rpc_raw(create_only, "update_path", {"slug": "x", "audience": "beginner"})
    assert denied.status_code == 403 and denied.json()["code"] == "insufficient_scope"


def _rpc_raw(client: TestClient, name: str, arguments: dict[str, Any]) -> Any:
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }
    return client.post(MCP, json=message)


def test_the_tool_schemas_carry_the_slug_and_the_real_limits(editor: TestClient) -> None:
    reply = editor.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tools = {t["name"]: t for t in reply.json()["result"]["tools"]}
    update = tools["update_path"]["inputSchema"]
    assert update["required"] == ["slug"] and "status" not in update["properties"]
    assert update["properties"]["title"]["anyOf"][0]["$ref"]
    assert "list_owners" in tools["update_path"]["description"]
    assert "120" in tools["update_path"]["description"]
    links = tools["set_path_links"]["inputSchema"]
    assert links["required"] == ["slug"] and "links" in links["properties"]


def test_mcp_and_rest_give_the_same_results_and_errors(
    editor: TestClient, admin: TestClient
) -> None:
    slug = _new_path(editor)
    owner = _trainers(admin)[0]
    payload = {"owner": owner, "audience": "advanced", "title": _t("Same")}
    rest = editor.patch(f"{PATHS}/{slug}", json=payload).json()
    result = _rpc(editor, "update_path", {"slug": slug, **payload})
    assert result["isError"] is False
    assert result["structuredContent"] == rest
    links = _rpc(editor, "set_path_links", {"slug": slug, "links": LINKS})
    assert links["structuredContent"] == {"links": LINKS}
    bad_hours = {"essentials": 9, "practitioner": 3, "mastery": 4}
    for arguments, code in (
        ({"slug": "nope", "audience": "advanced"}, "path_not_found"),
        ({"slug": slug, "backup_owner": "no-such-trainer"}, "trainer_not_found"),
        ({"slug": slug, "hours": bad_hours}, "invalid_hours"),
        ({"slug": slug, "status": "live"}, "validation_error"),
        ({"slug": slug}, "validation_error"),
        ({"audience": "advanced"}, "validation_error"),
    ):
        refused = _rpc(editor, "update_path", arguments)
        assert refused["isError"] is True, arguments
        assert code in refused["content"][0]["text"], arguments
    bad_link = [{**LINKS[0], "url": "http://x.example"}]
    refused = _rpc(editor, "set_path_links", {"slug": slug, "links": bad_link})
    assert refused["isError"] is True and "invalid_url" in refused["content"][0]["text"]
