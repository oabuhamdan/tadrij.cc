"""`PUT /api/ai/paths/{slug}/status` and the MCP tool `set_path_status` (spec feature 8
`ai-publish`, ADR 0018): the admin go-live rule, scope and reach, the audit pair, idempotence,
and a live path reaching every public surface like one an admin made live."""

from collections.abc import Iterator
from pathlib import Path as FilePath
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, with_csrf

pytest_plugins = ["tests.seo_fixtures"]

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
PATHS = "/api/ai/paths"
ADMIN_PATHS = "/api/admin/paths"
MCP = "/api/mcp"
HUMAN_PATH = "web-development"  # live, made by people
DRAFT_HUMAN_PATH = "devops"  # replaced below by whichever seeded path is not live
HOURS = {"essentials": 10, "practitioner": 20, "mastery": 30}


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
    settings.setdefault("ai_paths_writes_per_minute", 600)
    client = client_for(app_factory(**settings))
    client.headers["Authorization"] = f"Bearer {issued.json()['secret']}"
    return client


@pytest.fixture
def publisher(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """Creates, edits and publishes; its reach is the paths a model made."""
    return _bearer(admin, app_factory, ["paths:create", "paths:edit", "paths:publish"])


@pytest.fixture
def wide(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """Publishes any path (`paths:all`)."""
    return _bearer(admin, app_factory, ["paths:publish", "paths:all"])


def _t(en: str) -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _new_path(client: TestClient, *, ready: bool = True, title: str = "Intro to Rust") -> str:
    """A model-made draft; `ready` gives it the audience and hours a live path needs."""
    first: dict[str, Any] = {"ref": "s", "title": _t("Start"), "comes_after": None, "levels": []}
    body: dict[str, Any] = {
        "title": _t(title),
        "summary": _t("Learn it"),
        "field": "software",
        "topics": [first],
    }
    if ready:
        body |= {"audience": "beginner", "hours": HOURS}
    response = client.post(PATHS, json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["path"]["slug"])


def _put(client: TestClient, slug: str, status: str) -> Any:
    return client.put(f"{PATHS}/{slug}/status", json={"status": status})


def _tool(client: TestClient, arguments: dict[str, Any]) -> Any:
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "set_path_status", "arguments": arguments},
    }
    return client.post(MCP, json=message)


def _status_calls(db_session: Session) -> list[tuple[str, str | None, str | None]]:
    rows = db_session.scalars(
        select(AiPathCall).where(AiPathCall.tool == "set_path_status").order_by(AiPathCall.id)
    )
    return [(r.outcome, r.status_before, r.status_after) for r in rows]


def _admin_row(admin: TestClient, slug: str) -> dict[str, Any]:
    rows = admin.get(ADMIN_PATHS, params={"limit": 100}).json()["items"]
    row: dict[str, Any] = next(r for r in rows if r["slug"] == slug)
    return row


def test_every_transition_answers_with_both_statuses_and_the_admin_list_follows(
    publisher: TestClient, admin: TestClient, db_session: Session
) -> None:
    slug = _new_path(publisher)
    steps = ["live", "coming_soon", "draft", "coming_soon", "live", "draft"]
    previous = "draft"
    for status in steps:
        response = _put(publisher, slug, status)
        assert response.status_code == 200, response.text
        body = response.json()
        assert (body["slug"], body["status"], body["previous_status"]) == (slug, status, previous)
        assert body["go_live"]["ready"] is True and body["go_live"]["missing"] == []
        assert _admin_row(admin, slug)["status"] == status
        previous = status
    assert _status_calls(db_session) == [
        ("changed", before, after) for before, after in zip(["draft", *steps], steps, strict=False)
    ]


@pytest.mark.parametrize("status", ["archived", "Live", "", None, 1])
def test_other_values_extra_keys_and_a_missing_status_are_422(
    publisher: TestClient, status: object
) -> None:
    slug = _new_path(publisher)
    assert publisher.put(f"{PATHS}/{slug}/status", json={"status": status}).status_code == 422
    assert publisher.put(f"{PATHS}/{slug}/status", json={}).status_code == 422
    extra = publisher.put(f"{PATHS}/{slug}/status", json={"status": "live", "note": "x"})
    assert extra.status_code == 422


def test_live_without_owner_audience_or_hours_is_409_naming_them_and_changes_nothing(
    publisher: TestClient, wide: TestClient, db_session: Session
) -> None:
    slug = _new_path(publisher, ready=False)
    refused = _put(publisher, slug, "live")
    assert (refused.status_code, refused.json()["code"]) == (409, "path_incomplete")
    assert set(refused.json()["fields"]) == {"audience", "hours"}
    assert publisher.get(f"{PATHS}/{slug}").json()["status"] == "draft"
    owned = db_session.scalars(select(Path).where(Path.slug == slug)).one()
    owned.owner_id = None
    db_session.flush()
    nothing = _put(wide, slug, "live").json()
    assert set(nothing["fields"]) == {"owner", "audience", "hours"}
    assert _status_calls(db_session) == [
        ("rejected", "draft", None),
        ("rejected", "draft", None),
    ]
    fixed = publisher.patch(f"{PATHS}/{slug}", json={"audience": "beginner", "hours": HOURS})
    assert fixed.status_code == 200, fixed.text
    owned.owner_id = db_session.scalars(select(Trainer.id).limit(1)).one()
    db_session.flush()
    assert _put(publisher, slug, "live").status_code == 200


def test_the_same_status_writes_nothing_to_the_path_and_is_still_audited(
    publisher: TestClient, db_session: Session
) -> None:
    slug = _new_path(publisher)
    assert _put(publisher, slug, "live").status_code == 200
    stamp = db_session.scalars(select(Path.updated_at).where(Path.slug == slug)).one()
    again = _put(publisher, slug, "live")
    assert (again.status_code, again.json()["status"], again.json()["previous_status"]) == (
        200,
        "live",
        "live",
    )
    db_session.expire_all()
    assert db_session.scalars(select(Path.updated_at).where(Path.slug == slug)).one() == stamp
    assert _status_calls(db_session)[-1] == ("changed", "live", "live")
    assert len(_status_calls(db_session)) == 2


def test_an_incomplete_live_path_may_be_set_to_live_again_without_a_check(
    wide: TestClient, db_session: Session
) -> None:
    """Idempotence skips the update, so it never rewrites or re-validates a stored status."""
    again = _put(wide, HUMAN_PATH, "live")
    assert (again.status_code, again.json()["previous_status"]) == (200, "live")


def test_scope_reach_and_the_switch(
    admin: TestClient,
    app_factory: AppFactory,
    publisher: TestClient,
    wide: TestClient,
    db_session: Session,
) -> None:
    slug = _new_path(publisher)
    for scopes in (["paths:create"], ["paths:edit"], ["paths:create", "paths:edit"]):
        limited = _bearer(admin, app_factory, scopes)
        denied = _put(limited, slug, "live")
        assert (denied.status_code, denied.json()["code"]) == (403, "insufficient_scope")
        assert _tool(limited, {"slug": slug, "status": "live"}).status_code == 403
    outcomes = [row[0] for row in _status_calls(db_session)]
    assert outcomes == ["denied"] * 6
    out = _put(publisher, HUMAN_PATH, "draft")
    assert (out.status_code, out.json()["code"]) == (404, "path_not_found")
    assert _put(publisher, "Bad Slug!", "draft").status_code == 404
    assert _status_calls(db_session)[-2:] == [("rejected", None, None)] * 2
    assert _put(wide, HUMAN_PATH, "coming_soon").json()["previous_status"] == "live"
    assert _put(wide, HUMAN_PATH, "live").status_code == 200
    assert admin.put(SETTING, json={"enabled": False}).status_code == 200
    off = _put(wide, HUMAN_PATH, "draft")
    assert (off.status_code, off.json()["code"]) == (403, "ai_paths_disabled")


def test_a_token_cannot_hold_all_without_publish_or_edit(admin: TestClient) -> None:
    bad = admin.post(
        TOKENS, json={"label": "x", "expires_in_days": 30, "scopes": ["paths:create", "paths:all"]}
    )
    assert bad.status_code == 422


def test_the_write_limit_applies(admin: TestClient, app_factory: AppFactory) -> None:
    limited = _bearer(
        admin, app_factory, ["paths:publish", "paths:all"], ai_paths_writes_per_minute=1
    )
    assert _put(limited, HUMAN_PATH, "live").status_code == 200
    again = _put(limited, HUMAN_PATH, "live")
    assert (again.status_code, again.json()["code"]) == (429, "rate_limited")


def test_mcp_gives_the_rest_result_and_a_refusal_is_an_error_result(
    publisher: TestClient, admin: TestClient, app_factory: AppFactory
) -> None:
    slug = _new_path(publisher)
    rest = _put(publisher, slug, "coming_soon").json()
    result = _tool(publisher, {"slug": slug, "status": "live"}).json()["result"]
    assert result["isError"] is False
    assert result["structuredContent"]["previous_status"] == "coming_soon"
    assert rest["previous_status"] == "draft"
    bare = _new_path(publisher, ready=False, title="Bare path")
    refused = _tool(publisher, {"slug": bare, "status": "live"}).json()["result"]
    assert refused["isError"] is True
    assert "path_incomplete" in refused["content"][0]["text"]
    assert "audience" in refused["content"][0]["text"]
    invalid = _tool(publisher, {"slug": slug, "status": "archived"}).json()["result"]
    assert invalid["isError"] is True
    gone = _tool(publisher, {"slug": HUMAN_PATH, "status": "draft"}).json()["result"]
    assert gone["isError"] is True and "path_not_found" in gone["content"][0]["text"]
    only_edit = _bearer(admin, app_factory, ["paths:edit"])
    listed = only_edit.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert "set_path_status" not in [t["name"] for t in listed.json()["result"]["tools"]]
    full = publisher.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool = next(t for t in full.json()["result"]["tools"] if t["name"] == "set_path_status")
    assert "PUBLIC" in tool["description"] and "OFF THE SITE" in tool["description"]
    assert tool["inputSchema"]["required"] == ["slug", "status"]


def test_a_model_made_live_path_is_public_everywhere_and_draft_removes_it(
    publisher: TestClient,
    app_factory: AppFactory,
    db_session: Session,
    shell_file: FilePath,
) -> None:
    slug = _new_path(publisher)

    def surfaces() -> tuple[bool, int, int, int]:
        # a fresh app each time: rendered SEO pages are cached per app
        public = client_for(app_factory(web_shell_url=str(shell_file)))
        cards = public.get("/api/paths", params={"limit": 100}).json()["items"]
        return (
            slug in [c["slug"] for c in cards],
            public.get(f"/api/paths/{slug}/map").status_code,
            public.get(f"/api/seo/page/en/roadmaps/{slug}").status_code,
            public.get("/api/seo/sitemap.xml").text.count(f"/roadmaps/{slug}"),
        )

    assert surfaces() == (False, 404, 410, 0)
    assert _put(publisher, slug, "live").status_code == 200
    on_list, on_map, on_seo, in_sitemap = surfaces()
    assert (on_list, on_map, on_seo) == (True, 200, 200) and in_sitemap > 0
    # The owner is the issuer's unlisted profile: never named on a public surface.
    profile = db_session.scalars(select(Trainer).where(Trainer.listed.is_(False))).first()
    assert profile is not None
    public = client_for(app_factory(web_shell_url=str(shell_file)))
    card = next(c for c in public.get("/api/paths").json()["items"] if c["slug"] == slug)
    assert card["owner"] is None
    assert public.get(f"/api/paths/{slug}/map").json()["owner"] is None
    page = public.get(f"/api/seo/page/en/roadmaps/{slug}").text
    assert profile.slug not in page and profile.name_en not in page
    assert profile.slug not in public.get("/api/seo/sitemap.xml").text
    assert _put(publisher, slug, "draft").status_code == 200
    assert surfaces()[:3] == (False, 404, 410)
    assert surfaces()[3] == 0


def test_the_same_path_made_live_by_an_admin_looks_the_same_to_the_public(
    publisher: TestClient, admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    slug = _new_path(publisher)
    assert admin.patch(f"{ADMIN_PATHS}/{slug}", json={"status": "live"}).status_code == 200
    public = client_for(app_factory())
    by_admin = (
        public.get(f"/api/paths/{slug}").json(),
        public.get(f"/api/paths/{slug}/map").json(),
    )
    assert _put(publisher, slug, "draft").status_code == 200
    assert _put(publisher, slug, "live").status_code == 200
    by_model = (
        public.get(f"/api/paths/{slug}").json(),
        public.get(f"/api/paths/{slug}/map").json(),
    )
    assert by_model == by_admin
    db_session.execute(update(Path).where(Path.slug == slug).values(status="live"))


def test_create_then_publish_end_to_end_is_audited_with_ids(
    publisher: TestClient, db_session: Session
) -> None:
    slug = _new_path(publisher)
    assert _put(publisher, slug, "live").status_code == 200
    path_id = db_session.scalars(select(Path.id).where(Path.slug == slug)).one()
    rows = db_session.scalars(
        select(AiPathCall)
        .where(AiPathCall.tool.in_(["create_path", "set_path_status"]))
        .order_by(AiPathCall.id)
    ).all()
    assert [(r.tool, r.outcome, r.status_before, r.status_after, r.path_id) for r in rows] == [
        ("create_path", "created", None, "draft", path_id),
        ("set_path_status", "changed", "draft", "live", path_id),
    ]
