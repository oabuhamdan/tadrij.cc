"""`POST /api/ai/paths` (spec feature 3 `ai-create`): a whole draft path in one transaction."""

import copy
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, select
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall
from app.auth.models import Account
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmap_map.models import Resource, TopicLevel
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
CREATE = "/api/ai/paths"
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


def _issue(admin: TestClient) -> str:
    response = admin.post(TOKENS, json={"label": "Claude", "expires_in_days": 30})
    assert response.status_code == 201, response.text
    return str(response.json()["secret"])


def _bearer(app_factory: AppFactory, secret: str) -> TestClient:
    client = client_for(app_factory(ai_paths_per_minute=600))
    client.headers["Authorization"] = f"Bearer {secret}"
    return client


@pytest.fixture
def api(admin: TestClient, app_factory: AppFactory) -> TestClient:
    """A model's client: bearer token of the signed-in admin, no cookies, no CSRF token."""
    return _bearer(app_factory, _issue(admin))


def _t(en: str = "Text") -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _resource(**changes: Any) -> dict[str, Any]:
    return {"kind": "article", "title": _t("Read this"), "url": "https://example.com/a", **changes}


def _level(**changes: Any) -> dict[str, Any]:
    return {
        "summary": _t("Summary"),
        "hours": 5,
        "checklist": [_t("Do it")],
        "resources": [_resource()],
        **changes,
    }


def _topic(ref: str, comes_after: str | None = None, **changes: Any) -> dict[str, Any]:
    return {
        "ref": ref,
        "title": _t(f"Topic {ref}"),
        "comes_after": comes_after,
        "levels": [_level()],
        **changes,
    }


def _body(**changes: Any) -> dict[str, Any]:
    return {
        "title": _t("Intro to Rust"),
        "summary": _t("Learn Rust"),
        "field": "software",
        "topics": [_topic("start")],
        **changes,
    }


def _chain(count: int, **changes: Any) -> list[dict[str, Any]]:
    """`count` topics, each after the one before."""
    return [_topic(f"t{i}", f"t{i - 1}" if i else None, **changes) for i in range(count)]


def _calls(db_session: Session) -> list[AiPathCall]:
    return list(db_session.scalars(select(AiPathCall).order_by(AiPathCall.id)))


def _counts(db_session: Session) -> tuple[int, int, int]:
    return (
        db_session.scalar(select(func.count()).select_from(Path)) or 0,
        db_session.scalar(select(func.count()).select_from(Topic)) or 0,
        db_session.scalar(select(func.count()).select_from(Resource)) or 0,
    )


def test_a_valid_body_creates_a_draft_owned_by_the_admins_profile(
    api: TestClient, admin: TestClient, client: TestClient, db_session: Session
) -> None:
    body = _body(
        topics=[
            _topic("html", levels=[_level(), _level(hours=9, resources=[])]),
            _topic("css", "html"),
            _topic("pick", "html", kind="fork", levels=[]),
            _topic("done", "css", kind="milestone", levels=[]),
        ]
    )
    response = api.post(CREATE, json=body)
    assert response.status_code == 201, response.text
    out = response.json()
    assert out["path"] == {
        "slug": "intro-to-rust",
        "title": {"ar": "نص Intro to Rust", "en": "Intro to Rust"},
        "status": "draft",
    }
    assert [t["ref"] for t in out["topics"]] == ["html", "css", "pick", "done"]
    assert out["editor_url"].endswith("/owner/editor?path=intro-to-rust")
    path = db_session.scalars(select(Path).where(Path.slug == "intro-to-rust")).one()
    muna = db_session.scalars(select(Account).where(Account.email == "muna@tadrij.example")).one()
    profile = db_session.scalars(select(Trainer).where(Trainer.user_id == muna.id)).one()
    assert (path.status, path.owner_id, path.audience) == ("draft", profile.id, None)
    assert "intro-to-rust" not in [p["slug"] for p in client.get("/api/paths").json()["items"]]
    assert client.get("/api/paths/intro-to-rust/map").status_code == 404
    listed = admin.get("/api/admin/paths", params={"limit": 100}).json()["items"]
    row = next(r for r in listed if r["slug"] == "intro-to-rust")
    assert (row["status"], row["last_reviewed_on"], row["owner"]["slug"]) == (
        "draft",
        None,
        profile.slug,
    )
    options = admin.get("/api/admin/paths/owner-options", params={"limit": 100}).json()["items"]
    assert profile.slug in [o["slug"] for o in options]


def test_the_editor_reads_back_exactly_what_was_sent(api: TestClient, admin: TestClient) -> None:
    body = _body(
        topics=[
            _topic(
                "html",
                levels=[
                    _level(
                        checklist=[_t("One"), _t("Two")],
                        resources=[
                            _resource(
                                title=_t("Docs"),
                                meta=_t("12 min"),
                                steps=[_t("Step")],
                                links=[{"label": _t("More"), "url": "https://example.com/b"}],
                            ),
                            _resource(kind="project", url=None, title=_t("Build")),
                        ],
                    ),
                    _level(hours=9, resources=[]),
                ],
            ),
            _topic("css", "html"),
            _topic("pick", "html", kind="fork", levels=[]),
        ]
    )
    out = api.post(CREATE, json=body).json()
    slugs = {t["ref"]: t["slug"] for t in out["topics"]}
    editor = admin.get(f"/api/owner/paths/{out['path']['slug']}/editor").json()
    by_slug = {n["slug"]: n for n in editor["topics"]}
    assert [by_slug[slugs[r]]["kind"] for r in ("html", "css", "pick")] == [
        "topic",
        "topic",
        "fork",
    ]
    assert by_slug[slugs["css"]]["comes_after"][0]["slug"] == slugs["html"]
    detail = admin.get(
        f"/api/owner/paths/{out['path']['slug']}/topics/{slugs['html']}/editor"
    ).json()
    first, second, third = detail["levels"]
    assert (first["depth"], first["hours"], second["depth"], second["hours"]) == (1, 5, 2, 9)
    assert third["offered"] is False
    assert [c["en"] for c in first["checklist"]] == ["One", "Two"]
    docs, project = first["resources"]
    assert (docs["title"]["en"], docs["url"], docs["meta"]["en"]) == (
        "Docs",
        "https://example.com/a",
        "12 min",
    )
    assert docs["links"][0]["url"] == "https://example.com/b"
    assert (project["kind"], project["url"]) == ("project", None)
    fork = admin.get(f"/api/owner/paths/{out['path']['slug']}/topics/{slugs['pick']}/editor")
    assert fork.json()["levels"] == []


def test_a_second_path_with_the_same_title_gets_the_next_slug(api: TestClient) -> None:
    first = api.post(CREATE, json=_body()).json()
    second = api.post(CREATE, json=_body()).json()
    assert (first["path"]["slug"], second["path"]["slug"]) == ("intro-to-rust", "intro-to-rust-2")
    assert first["topics"][0]["slug"] == second["topics"][0]["slug"] == "topic-start"


@pytest.mark.parametrize(
    ("change", "ok"),
    [
        (lambda b: b["topics"].__setitem__(slice(None), _chain(30, levels=[])), True),
        (lambda b: b["topics"].__setitem__(slice(None), _chain(31, levels=[])), False),
        (lambda b: b.__setitem__("topics", []), False),
        (lambda b: b["title"].__setitem__("en", "x" * 120), True),
        (lambda b: b["title"].__setitem__("en", "x" * 121), False),
        (lambda b: b["summary"].__setitem__("ar", "x" * 400), True),
        (lambda b: b["summary"].__setitem__("ar", "x" * 401), False),
        (lambda b: b["topics"][0]["title"].__setitem__("en", "x" * 120), True),
        (lambda b: b["topics"][0]["title"].__setitem__("en", "x" * 121), False),
        (lambda b: b["topics"][0]["levels"][0]["summary"].__setitem__("en", "x" * 300), True),
        (lambda b: b["topics"][0]["levels"][0]["summary"].__setitem__("en", "x" * 301), False),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("hours", 1), True),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("hours", 500), True),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("hours", 0), False),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("hours", 501), False),
        (lambda b: b["topics"][0].__setitem__("levels", [_level(resources=[])] * 3), True),
        (lambda b: b["topics"][0].__setitem__("levels", [_level(resources=[])] * 4), False),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("checklist", [_t()] * 10), True),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("checklist", [_t()] * 11), False),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("resources", [_resource()] * 8), True),
        (lambda b: b["topics"][0]["levels"][0].__setitem__("resources", [_resource()] * 9), False),
        (lambda b: b["topics"][0].__setitem__("ref", "A b"), False),
        (lambda b: b["topics"][0].__setitem__("ref", "r" * 32), True),
        (lambda b: b["topics"][0].__setitem__("ref", "r" * 33), False),
    ],
)
def test_the_limits_equal_the_editors(
    api: TestClient, change: Any, ok: bool, db_session: Session
) -> None:
    body = _body()
    change(body)
    before = _counts(db_session)
    response = api.post(CREATE, json=body)
    assert response.status_code == (201 if ok else 422), response.text
    if not ok:
        assert _counts(db_session) == before


@pytest.mark.parametrize(
    "extra", [{"status": "live"}, {"owner": "layla-haddad"}, {"cover_url": "https://x.io/c.png"}]
)
def test_unknown_keys_are_refused(api: TestClient, extra: dict[str, Any]) -> None:
    for body in (
        {**_body(), **extra},
        {**_body(), "hours": {"essentials": 1, "practitioner": 2, "mastery": 3}},
        _body(topics=[{**_topic("a"), "position": 1}]),
    ):
        response = api.post(CREATE, json=body)
        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


def _resources_spread(total: int) -> dict[str, Any]:
    """A body with `total` resources over up to 30 topics, eight to a level."""
    topics, left = [], total
    for i in range(30):
        count = min(left, 8)
        left -= count
        levels = [_level(resources=[_resource()] * count)]
        topics.append(_topic(f"t{i}", f"t{i - 1}" if i else None, levels=levels))
    return _body(topics=topics)


def test_a_hundred_and_fifty_resources_are_the_most_a_call_holds(
    api: TestClient, db_session: Session
) -> None:
    assert api.post(CREATE, json=_resources_spread(150)).status_code == 201
    before = _counts(db_session)
    response = api.post(CREATE, json=_resources_spread(151))
    assert (response.status_code, response.json()["code"]) == (422, "too_many_resources")
    assert _counts(db_session) == before


@pytest.mark.parametrize(
    ("topics", "code", "field"),
    [
        ([_topic("a"), _topic("a", "a")], "unknown_ref", "topics.1.ref"),
        ([_topic("a"), _topic("b", "c"), _topic("c", "a")], "unknown_ref", "topics.1.comes_after"),
        ([_topic("a"), _topic("b", "zzz")], "unknown_ref", "topics.1.comes_after"),
        ([_topic("a", "a")], "unknown_ref", "topics.0.comes_after"),
        ([_topic("a"), _topic("b")], "needs_parent", "topics.1"),
        ([_topic("a", kind="fork", levels=[])], "needs_parent", "topics.0"),
        ([_topic("a"), _topic("f", "a", kind="fork", levels=[_level()])], "no_levels", None),
        (
            [
                _topic("a"),
                _topic("f", "a", kind="fork", levels=[]),
                _topic("m", "f", kind="milestone", levels=[]),
            ],
            "parent_must_be_topic",
            "topics.2",
        ),
    ],
)
def test_bad_refs_and_structure_are_422_naming_the_item(
    api: TestClient,
    db_session: Session,
    topics: list[dict[str, Any]],
    code: str,
    field: str | None,
) -> None:
    before = _counts(db_session)
    response = api.post(CREATE, json=_body(topics=topics))
    assert response.status_code == 422, response.text
    assert response.json()["code"] == code
    if field is not None:
        assert field in response.json()["fields"]
    assert _counts(db_session) == before


def test_an_unknown_field_is_invalid_choice(api: TestClient) -> None:
    response = api.post(CREATE, json=_body(field="nope"))
    assert response.status_code == 422
    assert response.json()["fields"] == {"field": "invalid_choice"}


@pytest.mark.parametrize(
    ("resource", "key", "reason"),
    [
        (_resource(url="http://example.com/a"), "url", "invalid_url"),
        (_resource(url="https://user:pw@example.com/a"), "url", "invalid_url"),
        (_resource(url="https://192.168.0.1/a"), "url", "invalid_url"),
        (_resource(url="https://example.com/" + "a" * 2050), "url", "invalid_url"),
        (_resource(kind="project", url="https://example.com/a"), "url", "url_not_allowed"),
        (_resource(url=None), "url", "missing"),
        (_resource(meta={"en": "only english"}), "meta", "both_languages"),
        (
            _resource(links=[{"label": _t("L"), "url": "ftp://example.com"}]),
            "links",
            "invalid_url",
        ),
    ],
)
def test_resource_rules_equal_the_editor_and_name_the_resource(
    api: TestClient,
    db_session: Session,
    resource: dict[str, Any],
    key: str,
    reason: str,
) -> None:
    topics = _chain(3)
    topics[2]["levels"][0]["resources"] = [_resource(), resource]
    before = _counts(db_session)
    response = api.post(CREATE, json=_body(topics=topics))
    assert response.status_code == 422, response.text
    fields = response.json()["fields"]
    assert any(k.startswith("topics.2.levels.0.resources.1") for k in fields), fields
    assert reason in fields.values()
    assert _counts(db_session) == before


def test_the_error_key_for_a_bad_url_is_the_full_position(api: TestClient) -> None:
    topics = _chain(3)
    topics[2]["levels"][0]["resources"] = [_resource(), _resource(url="http://example.com")]
    response = api.post(CREATE, json=_body(topics=topics))
    assert response.json()["fields"] == {"topics.2.levels.0.resources.1.url": "invalid_url"}


def test_a_failure_leaves_nothing_behind_and_is_audited_once(
    api: TestClient, admin: TestClient, db_session: Session
) -> None:
    topics = _chain(3)
    topics[2]["levels"][0]["resources"] = [_resource(url="http://example.com")]
    before = _counts(db_session)
    levels = db_session.scalar(select(func.count()).select_from(TopicLevel))
    assert api.post(CREATE, json=_body(topics=topics)).status_code == 422
    assert _counts(db_session) == before
    assert levels == db_session.scalar(select(func.count()).select_from(TopicLevel))
    assert "intro-to-rust" not in [
        p["slug"] for p in admin.get("/api/admin/paths", params={"limit": 100}).json()["items"]
    ]
    calls = _calls(db_session)
    assert [(c.tool, c.outcome, c.path_id) for c in calls] == [("create_path", "rejected", None)]


def test_success_is_audited_with_ids_only(
    api: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("INFO", logger="tadrij.ai"):
        response = api.post(CREATE, json=_body(title=_t("Secretive Title")))
    assert response.status_code == 201
    path = db_session.scalars(select(Path).where(Path.slug == "secretive-title")).one()
    call = _calls(db_session)[0]
    assert (call.tool, call.outcome, call.path_id) == ("create_path", "created", path.id)
    lines = [r.getMessage() for r in caplog.records if r.name == "tadrij.ai"]
    assert lines == [
        f"ai.call token={call.token_id} tool=create_path path={path.id} outcome=created"
    ]
    assert "Secretive" not in " ".join(r.getMessage() for r in caplog.records)


def test_with_the_switch_off_nothing_is_created(
    api: TestClient, admin: TestClient, db_session: Session
) -> None:
    admin.put(SETTING, json={"enabled": False})
    before = _counts(db_session)
    response = api.post(CREATE, json=_body())
    assert (response.status_code, response.json()["code"]) == (403, "ai_paths_disabled")
    assert _counts(db_session) == before
    assert [(c.tool, c.outcome) for c in _calls(db_session)] == [("create_path", "disabled")]


def test_no_token_and_a_session_alone_are_401(
    app_factory: AppFactory, admin: TestClient, client: TestClient
) -> None:
    for caller in (client_for(app_factory()), admin):
        response = caller.post(CREATE, json=_body())
        assert (response.status_code, response.json()["code"]) == (401, "invalid_token")
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_a_session_cookie_with_a_token_still_needs_csrf(api: TestClient, admin: TestClient) -> None:
    mixed = client_for(api.app)  # type: ignore[arg-type]
    mixed.headers["Authorization"] = api.headers["Authorization"]
    mixed.cookies.set("tadrij_session", admin.cookies["tadrij_session"])
    response = mixed.post(CREATE, json=_body())
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_an_admin_whose_trainer_profile_is_gone_gets_409(
    api: TestClient, db_session: Session
) -> None:
    db_session.execute(delete(Trainer).where(Trainer.slug == "admin-1"))
    muna = db_session.scalars(select(Account).where(Account.email == "muna@tadrij.example")).one()
    db_session.execute(delete(Trainer).where(Trainer.user_id == muna.id))
    db_session.flush()
    before = _counts(db_session)
    response = api.post(CREATE, json=_body())
    assert (response.status_code, response.json()["code"]) == (409, "needs_trainer_profile")
    assert _counts(db_session) == before
    assert [c.outcome for c in _calls(db_session)] == ["rejected"]


def test_the_queries_grow_with_the_nodes_written_not_faster(
    api: TestClient, engine: Engine
) -> None:
    def statements(topics: int) -> int:
        seen: list[str] = []

        def count(*args: Any) -> None:
            seen.append(args[2])

        event.listen(engine, "before_cursor_execute", count)
        try:
            body = _body(title=_t(f"Count {topics}"), topics=_chain(topics))
            assert api.post(CREATE, json=copy.deepcopy(body)).status_code == 201
        finally:
            event.remove(engine, "before_cursor_execute", count)
        return len(seen)

    one, six = statements(1), statements(6)
    assert six <= one * 6
