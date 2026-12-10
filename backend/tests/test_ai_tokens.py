"""AI path tokens (spec feature 2 `ai-tokens`): issue, list, revoke and bearer authentication."""

import hashlib
import json
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path as FilePath
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select, text, update
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall, AiToken
from app.auth.models import Account, AccountRole
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from app.trainers.models import Trainer
from tests.conftest import FROZEN_NOW, AppFactory, client_for, make_settings, with_csrf

pytest_plugins = ["tests.seo_fixtures"]  # fixture: shell_file

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
FIELDS = "/api/ai/fields"


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""

    def clear() -> None:
        with engine.begin() as connection:
            connection.execute(delete(RateLimitCounter))

    clear()
    yield None
    clear()


def _sign_in(app_factory: AppFactory, email: str, **settings: Any) -> TestClient:
    browser = with_csrf(client_for(app_factory(**settings)))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    return _sign_in(app_factory, "muna@tadrij.example")


@pytest.fixture
def on(admin: TestClient) -> TestClient:
    """The admin, with AI path creation switched on."""
    assert admin.put(SETTING, json={"enabled": True}).status_code == 200
    return admin


def _issue(admin: TestClient, label: str = "Claude", days: int = 30) -> dict[str, Any]:
    response = admin.post(TOKENS, json={"label": label, "expires_in_days": days})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def _bearer(app_factory: AppFactory, secret: str, **settings: Any) -> TestClient:
    client = client_for(app_factory(**settings))
    client.headers["Authorization"] = f"Bearer {secret}"
    return client


def test_issuing_returns_the_secret_once_and_stores_only_its_hash(
    on: TestClient, db_session: Session
) -> None:
    first = on.post(TOKENS, json={"label": "Claude", "expires_in_days": 30})
    second = _issue(on)
    assert first.status_code == 201
    assert first.headers["Cache-Control"] == "no-store"
    secret = first.json()["secret"]
    assert secret.startswith("tdj_") and len(secret) >= 40
    assert secret != second["secret"]
    token = first.json()["token"]
    assert token["prefix"] == secret[:8]
    assert (token["status"], token["issued_by"], token["last_used_at"]) == (
        "active",
        "منى العمري",
        None,
    )
    row = db_session.scalars(select(AiToken).where(AiToken.id == token["id"])).one()
    assert row.token_hash == hashlib.sha256(secret.encode()).hexdigest()
    assert row.expires_at == datetime.fromisoformat(FROZEN_NOW) + timedelta(days=30)
    stored = json.dumps(
        [list(r) for r in db_session.execute(text("SELECT * FROM ai_token")).all()], default=str
    )
    assert secret not in stored
    listed = on.get(TOKENS)
    assert secret not in listed.text and "token_hash" not in listed.text


@pytest.mark.parametrize(
    ("body", "ok"),
    [
        ({"label": "x" * 60, "expires_in_days": 1}, True),
        ({"label": "x" * 61, "expires_in_days": 1}, False),
        ({"label": "   ", "expires_in_days": 1}, False),
        ({"label": "two\nlines", "expires_in_days": 1}, False),
        ({"label": "ok", "expires_in_days": 90}, True),
        ({"label": "ok", "expires_in_days": 0}, False),
        ({"label": "ok", "expires_in_days": 91}, False),
        ({"label": "ok"}, False),
        ({"label": "ok", "expires_in_days": 5, "scope": "x"}, False),
    ],
)
def test_the_issue_form_limits(on: TestClient, body: dict[str, Any], ok: bool) -> None:
    response = on.post(TOKENS, json=body)
    assert response.status_code == (201 if ok else 422), response.text
    if not ok:
        assert response.json()["code"] == "validation_error"


def test_a_label_is_trimmed(on: TestClient) -> None:
    assert _issue(on, "  Claude  ")["token"]["label"] == "Claude"


def test_issuing_needs_the_switch_on(admin: TestClient) -> None:
    response = admin.post(TOKENS, json={"label": "Claude", "expires_in_days": 30})
    assert (response.status_code, response.json()["code"]) == (409, "ai_paths_disabled")


def test_an_admin_without_a_trainer_profile_gets_a_minimal_one(
    on: TestClient, db_session: Session
) -> None:
    muna = db_session.scalars(select(Account).where(Account.email == "muna@tadrij.example")).one()
    assert db_session.scalar(select(Trainer.id).where(Trainer.user_id == muna.id)) is None
    _issue(on)
    _issue(on)
    profiles = db_session.scalars(select(Trainer).where(Trainer.user_id == muna.id)).all()
    assert len(profiles) == 1
    assert profiles[0].name_en == muna.display_name == profiles[0].name_ar
    assert not db_session.scalar(
        select(func.count())
        .select_from(AccountRole)
        .where(AccountRole.account_id == muna.id, AccountRole.role == "trainer")
    )


def test_the_twenty_first_active_token_is_refused(app_factory: AppFactory) -> None:
    on = _sign_in(app_factory, "muna@tadrij.example", rate_limit_writes_per_minute=1000)
    on.put(SETTING, json={"enabled": True})
    for _ in range(20):
        _issue(on)
    response = on.post(TOKENS, json={"label": "one more", "expires_in_days": 30})
    assert (response.status_code, response.json()["code"]) == (409, "too_many_tokens")
    first_id = on.get(TOKENS, params={"limit": 50}).json()["items"][-1]["id"]
    assert on.delete(f"{TOKENS}/{first_id}").status_code == 204
    assert on.post(TOKENS, json={"label": "again", "expires_in_days": 30}).status_code == 201


def test_the_list_is_paged_newest_first_with_status_and_issuer(
    on: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    old = _issue(on, "old", 1)["token"]
    _issue(on, "mid", 30)
    newest = _issue(on, "new", 30)["token"]
    on.delete(f"{TOKENS}/{newest['id']}")
    db_session.execute(
        text("UPDATE ai_token SET created_at = created_at - interval '2 days' WHERE id = :id"),
        {"id": old["id"]},
    )
    db_session.flush()
    page = on.get(TOKENS, params={"limit": 2}).json()
    assert (page["total"], page["limit"], page["offset"]) == (3, 2, 0)
    assert [t["label"] for t in page["items"]] == ["new", "mid"]
    assert page["items"][0]["status"] == "revoked"
    assert page["items"][0]["issued_by"] == "منى العمري"
    later = _sign_in_later(app_factory, days=2)
    rows = later.get(TOKENS, params={"limit": 2, "offset": 2}).json()["items"]
    assert [(r["label"], r["status"]) for r in rows] == [("old", "expired")]
    for bad in ({"limit": 0}, {"limit": 51}, {"offset": -1}, {"offset": 10001}):
        assert on.get(TOKENS, params=bad).status_code == 422


def _sign_in_later(app_factory: AppFactory, days: int) -> TestClient:
    """The admin on an app whose clock is `days` days after the frozen instant."""
    later = datetime.fromisoformat(FROZEN_NOW) + timedelta(days=days, minutes=1)
    app = app_factory(app_now=later)
    client = with_csrf(client_for(app))
    body = {"email": "muna@tadrij.example", "password": get_settings().demo_account_password}
    assert client.post("/api/auth/sign-in", json=body).status_code == 200
    return client


def test_a_token_lists_the_fields(on: TestClient, app_factory: AppFactory) -> None:
    secret = _issue(on)["secret"]
    api = _bearer(app_factory, secret)
    response = api.get(FIELDS)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["limit"] == 100 and body["total"] == len(body["items"]) > 0
    assert set(body["items"][0]) == {"slug", "name"}
    assert set(body["items"][0]["name"]) == {"ar", "en"}
    assert api.get(FIELDS, params={"limit": 1}).json()["items"] == body["items"][:1]
    assert api.get(FIELDS, params={"limit": 101}).status_code == 422


def _assert_invalid(response: Any) -> None:
    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_a_bad_or_missing_credential_is_one_generic_401(
    on: TestClient, app_factory: AppFactory
) -> None:
    secret = _issue(on)["secret"]
    bare = client_for(app_factory())
    _assert_invalid(bare.get(FIELDS))
    for header in (
        secret,
        f"Basic {secret}",
        "Bearer ",
        f"Bearer {secret}x",
        "Bearer " + "a" * 200,
    ):
        _assert_invalid(bare.get(FIELDS, headers={"Authorization": header}))
    messages = {bare.get(FIELDS, headers={"Authorization": h}).text for h in ("Bearer nope", "")}
    assert len(messages) == 1


def test_a_revoked_token_stops_at_once(on: TestClient, app_factory: AppFactory) -> None:
    issued = _issue(on)
    api = _bearer(app_factory, issued["secret"])
    assert api.get(FIELDS).status_code == 200
    assert on.delete(f"{TOKENS}/{issued['token']['id']}").status_code == 204
    _assert_invalid(api.get(FIELDS))


def test_an_expired_token_is_refused(on: TestClient, app_factory: AppFactory) -> None:
    secret = _issue(on, days=1)["secret"]
    later = datetime.fromisoformat(FROZEN_NOW) + timedelta(days=1, seconds=1)
    _assert_invalid(_bearer(app_factory, secret, app_now=later).get(FIELDS))
    just_before = datetime.fromisoformat(FROZEN_NOW) + timedelta(days=1, seconds=-1)
    assert _bearer(app_factory, secret, app_now=just_before).get(FIELDS).status_code == 200


def test_a_token_dies_with_its_issuers_admin_role(
    on: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    secret = _issue(on)["secret"]
    api = _bearer(app_factory, secret)
    assert api.get(FIELDS).status_code == 200
    db_session.execute(delete(AccountRole).where(AccountRole.role == "admin"))
    db_session.flush()
    _assert_invalid(api.get(FIELDS))


def test_a_session_cookie_is_not_a_token_and_a_token_is_not_a_session(
    on: TestClient, app_factory: AppFactory
) -> None:
    _assert_invalid(on.get(FIELDS))
    secret = _issue(on)["secret"]
    api = _bearer(app_factory, secret)
    assert api.get(TOKENS).status_code == 401
    assert api.get(TOKENS).json()["code"] == "not_signed_in"
    assert api.get(SETTING).status_code == 401


def test_with_the_switch_off_a_valid_token_is_403_and_audited(
    on: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    issued = _issue(on)
    api = _bearer(app_factory, issued["secret"])
    on.put(SETTING, json={"enabled": False})
    response = api.get(FIELDS)
    assert (response.status_code, response.json()["code"]) == (403, "ai_paths_disabled")
    calls = db_session.scalars(select(AiPathCall)).all()
    assert [(c.token_id, c.tool, c.outcome) for c in calls] == [
        (issued["token"]["id"], "list_fields", "disabled")
    ]
    _assert_invalid(client_for(app_factory()).get(FIELDS))  # wrong token still 401, not 403
    assert on.delete(f"{TOKENS}/{issued['token']['id']}").status_code == 204  # revoke works off


def test_a_listing_is_audited_with_ids_only(
    on: TestClient,
    app_factory: AppFactory,
    db_session: Session,
    caplog: pytest.LogCaptureFixture,
) -> None:
    issued = _issue(on)
    api = _bearer(app_factory, issued["secret"])
    with caplog.at_level("INFO", logger="tadrij.ai"):
        assert api.get(FIELDS).status_code == 200
    call = db_session.scalars(select(AiPathCall)).one()
    assert (call.token_id, call.tool, call.outcome, call.path_id) == (
        issued["token"]["id"],
        "list_fields",
        "listed",
        None,
    )
    lines = [r.getMessage() for r in caplog.records if r.name == "tadrij.ai"]
    assert lines == [f"ai.call token={call.token_id} tool=list_fields path=None outcome=listed"]


def test_the_per_token_rate_limit(on: TestClient, app_factory: AppFactory) -> None:
    first = _bearer(app_factory, _issue(on)["secret"], ai_paths_per_minute=3)
    second = _bearer(app_factory, _issue(on, "other")["secret"], ai_paths_per_minute=3)
    codes = [first.get(FIELDS).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    limited = first.get(FIELDS)
    assert limited.json()["code"] == "rate_limited" and int(limited.headers["Retry-After"]) >= 1
    assert second.get(FIELDS).status_code == 200


def test_last_used_is_stamped_and_not_rewritten_within_a_minute(
    on: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    issued = _issue(on)
    token_id = issued["token"]["id"]
    api = _bearer(app_factory, issued["secret"])
    api.get(FIELDS)
    stamped = db_session.scalars(select(AiToken.last_used_at).where(AiToken.id == token_id)).one()
    assert stamped == datetime.fromisoformat(FROZEN_NOW)
    soon = datetime.fromisoformat(FROZEN_NOW) + timedelta(seconds=59)
    _bearer(app_factory, issued["secret"], app_now=soon).get(FIELDS)
    db_session.expire_all()
    assert (
        db_session.scalars(select(AiToken.last_used_at).where(AiToken.id == token_id)).one()
        == stamped
    )
    later = datetime.fromisoformat(FROZEN_NOW) + timedelta(seconds=61)
    _bearer(app_factory, issued["secret"], app_now=later).get(FIELDS)
    db_session.expire_all()
    assert (
        db_session.scalars(select(AiToken.last_used_at).where(AiToken.id == token_id)).one()
        == later
    )


def test_revoking_is_idempotent_and_checks_the_id(on: TestClient) -> None:
    token_id = _issue(on)["token"]["id"]
    assert on.delete(f"{TOKENS}/{token_id}").status_code == 204
    first = on.get(TOKENS).json()["items"][0]["revoked_at"]
    assert on.delete(f"{TOKENS}/{token_id}").status_code == 204
    assert on.get(TOKENS).json()["items"][0]["revoked_at"] == first
    missing = on.delete(f"{TOKENS}/999999")
    assert (missing.status_code, missing.json()["code"]) == (404, "token_not_found")
    for bad in (0, 2**31):
        assert on.delete(f"{TOKENS}/{bad}").status_code == 422


def test_admin_routes_refuse_visitors_other_roles_and_a_missing_csrf_token(
    on: TestClient, app_factory: AppFactory
) -> None:
    calls: list[tuple[str, str, dict[str, Any] | None]] = [
        ("GET", TOKENS, None),
        ("POST", TOKENS, {"label": "x", "expires_in_days": 5}),
        ("DELETE", f"{TOKENS}/1", None),
    ]
    visitor = with_csrf(client_for(app_factory()))
    for method, url, body in calls:
        assert visitor.request(method, url, json=body).status_code == 401
    for email in ("nour@tadrij.example", "layla@tadrij.example"):
        person = _sign_in(app_factory, email)
        for method, url, body in calls:
            assert person.request(method, url, json=body).status_code == 403
    on.headers.pop("X-CSRF-Token")
    for method, url, body in calls[1:]:
        response = on.request(method, url, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_the_issue_route_is_rate_limited(on: TestClient) -> None:
    codes = [
        on.post(TOKENS, json={"label": str(i), "expires_in_days": 5}).status_code for i in range(30)
    ]
    assert 429 in codes


@pytest.mark.parametrize(
    ("scopes", "hours"),
    [
        (["paths:delete"], 1),
        ([], 1),
        (["paths:all"], 1),
        (["paths:create", "paths:edit", "paths:publish", "paths:all", "paths:create"], 1),
        (["paths:create"], -1),
    ],
)
def test_the_database_refuses_bad_scopes_and_an_expiry_before_creation(
    db_session: Session, scopes: list[str], hours: int
) -> None:
    from sqlalchemy.exc import IntegrityError

    account_id = db_session.scalars(select(Account.id)).first()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.execute(
            text(
                "INSERT INTO ai_token (admin_account_id, label, token_hash, token_prefix,"
                " scopes, created_at, expires_at) VALUES (:a, 'x', repeat('a', 64), 'tdj_abcd',"
                " CAST(:s AS varchar[]), now(), now() + make_interval(hours => :h))"
            ),
            {"a": account_id, "s": scopes, "h": hours},
        )


@pytest.mark.parametrize(
    ("scopes", "expected"),
    [
        (None, None),
        (["paths:edit"], ["paths:edit"]),
        (["paths:publish", "paths:create"], ["paths:create", "paths:publish"]),
        (["paths:edit", "paths:all"], ["paths:edit", "paths:all"]),
        (["paths:publish", "paths:all"], ["paths:publish", "paths:all"]),
        (["paths:create", "paths:edit", "paths:publish", "paths:all"], None),
    ],
)
def test_a_token_is_issued_with_the_scopes_asked_for(
    on: TestClient, scopes: list[str] | None, expected: list[str] | None
) -> None:
    body: dict[str, Any] = {"label": "Claude", "expires_in_days": 30}
    if scopes is not None:
        body["scopes"] = scopes
    response = on.post(TOKENS, json=body)
    assert response.status_code == 201, response.text
    shown = response.json()["token"]["scopes"]
    assert shown == (expected or ["paths:create", "paths:edit", "paths:publish", "paths:all"])
    listed = on.get(TOKENS).json()["items"][0]
    assert listed["scopes"] == shown and "scope" not in listed


@pytest.mark.parametrize(
    ("scopes", "reason"),
    [
        ([], "invalid"),
        (["paths:delete"], "invalid"),
        (["paths:edit", "paths:edit"], "invalid"),
        (["paths:create", "paths:create", "paths:edit", "paths:publish", "paths:all"], "invalid"),
        (["paths:all"], "all_needs_edit_or_publish"),
        (["paths:create", "paths:all"], "all_needs_edit_or_publish"),
        (None, "invalid_format"),
        ("paths:edit", "invalid_format"),
    ],
)
def test_bad_scopes_are_a_422_on_the_scopes_field(
    on: TestClient, scopes: object, reason: str
) -> None:
    response = on.post(TOKENS, json={"label": "Claude", "expires_in_days": 30, "scopes": scopes})
    assert response.status_code == 422, response.text
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"] == {"scopes": reason}


def test_scopes_are_asked_for_at_issue_only(on: TestClient) -> None:
    token = _issue(on)["token"]
    assert on.patch(f"{TOKENS}/{token['id']}", json={"scopes": ["paths:all"]}).status_code in (
        404,
        405,
    )
    assert on.get(TOKENS).json()["items"][0]["scopes"] == [
        "paths:create",
        "paths:edit",
        "paths:publish",
        "paths:all",
    ]


def test_the_default_rate_limit_is_three_hundred_a_minute() -> None:
    assert make_settings().ai_paths_per_minute == 300


def test_the_minimal_profile_is_in_no_public_listing(
    on: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    _issue(on)
    profile = db_session.scalars(select(Trainer).where(Trainer.name_en == "منى العمري")).one()
    assert profile.listed is False
    public = client_for(app_factory())
    names = [t["slug"] for t in public.get("/api/trainers", params={"limit": 100}).json()["items"]]
    assert profile.slug not in names
    assert public.get("/api/trainers", params={"limit": 100}).json()["total"] == len(names)
    missing = public.get(f"/api/trainers/{profile.slug}")
    assert (missing.status_code, missing.json()["code"]) == (404, "trainer_not_found")
    assert profile.slug not in public.get("/api/seo/sitemap.xml").text
    assert public.get(f"/api/seo/og/trainer/{profile.slug}.png").status_code == 404
    assert "layla-haddad" in names


def test_a_live_path_names_no_unlisted_owner(
    on: TestClient, app_factory: AppFactory, db_session: Session, shell_file: FilePath
) -> None:
    _issue(on)
    profile = db_session.scalars(select(Trainer).where(Trainer.name_en == "منى العمري")).one()
    slug = db_session.scalar(
        select(Path.slug).where(Path.status == "live", Path.owner_id.is_not(None)).limit(1)
    )
    db_session.execute(update(Path).where(Path.slug == slug).values(owner_id=profile.id))
    public = client_for(app_factory())
    card = next(i for i in public.get("/api/paths").json()["items"] if i["slug"] == slug)
    assert card["owner"] is None
    seo = client_for(app_factory(web_shell_url=str(shell_file)))
    page = seo.get(f"/api/seo/page/en/roadmaps/{slug}")
    assert page.status_code == 200
    assert profile.slug not in page.text and profile.name_en not in page.text
