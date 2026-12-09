"""`GET /api/admin/ai-paths/calls` (spec feature 5 `ai-audit`): the admin list of model calls."""

from collections.abc import Iterator
from typing import Any, get_args

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, text
from sqlalchemy.orm import Session

from app.ai_paths.audit import Tool
from app.ai_paths.models import AiPathCall
from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from tests.conftest import AppFactory, client_for, with_csrf

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
CALLS = "/api/admin/ai-paths/calls"
CREATE = "/api/ai/paths"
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


def _sign_in(app_factory: AppFactory, email: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    browser = _sign_in(app_factory, "muna@tadrij.example")
    assert browser.put(SETTING, json={"enabled": True}).status_code == 200
    return browser


def _issue(admin: TestClient, label: str = "Claude") -> dict[str, Any]:
    response = admin.post(TOKENS, json={"label": label, "expires_in_days": 30})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def _bearer(app_factory: AppFactory, secret: str) -> TestClient:
    client = client_for(app_factory(ai_paths_per_minute=600))
    client.headers["Authorization"] = f"Bearer {secret}"
    return client


def _t(en: str) -> dict[str, str]:
    return {"ar": f"نص {en}", "en": en}


def _body(title: str = "Calls Path") -> dict[str, Any]:
    level = {"summary": _t("s"), "hours": 3, "checklist": [], "resources": []}
    topic = {"ref": "a", "title": _t("A"), "comes_after": None, "levels": [level]}
    return {"title": _t(title), "summary": _t("sum"), "field": "software", "topics": [topic]}


def test_calls_show_outcome_token_and_path_newest_first(
    admin: TestClient, app_factory: AppFactory
) -> None:
    issued = _issue(admin, "Claude")
    api = _bearer(app_factory, issued["secret"])
    assert api.get(FIELDS).status_code == 200
    assert api.post(CREATE, json=_body()).status_code == 201
    assert api.post(CREATE, json={**_body("Bad"), "field": "no-such-field"}).status_code == 422
    admin.put(SETTING, json={"enabled": False})
    assert api.get(FIELDS).status_code == 403

    page = admin.get(CALLS).json()
    assert (page["total"], page["limit"], page["offset"]) == (4, 20, 0)
    rows = page["items"]
    assert [(r["tool"], r["outcome"]) for r in rows] == [
        ("list_fields", "disabled"),
        ("create_path", "rejected"),
        ("create_path", "created"),
        ("list_fields", "listed"),
    ]
    assert all(
        r["token"]
        == {
            "id": issued["token"]["id"],
            "label": "Claude",
            "scopes": ["paths:create"],
        }
        for r in rows
    )
    assert rows[2]["path"] == {"slug": "calls-path", "title": _t("Calls Path")}
    assert [r["path"] for r in (rows[0], rows[1], rows[3])] == [None, None, None]
    assert set(rows[0]) == {
        "id", "created_at", "tool", "outcome", "token", "path",
        "status_before", "status_after", "target",
    }  # fmt: skip
    assert all(r["status_before"] is None and r["target"] is None for r in rows)


def test_a_revoked_token_keeps_its_label_and_a_deleted_path_shows_null(
    admin: TestClient, app_factory: AppFactory, db_session: Session
) -> None:
    issued = _issue(admin, "Old key")
    api = _bearer(app_factory, issued["secret"])
    assert api.post(CREATE, json=_body("Gone Path")).status_code == 201
    assert admin.delete(f"{TOKENS}/{issued['token']['id']}").status_code == 204
    db_session.execute(text("DELETE FROM paths WHERE slug = 'gone-path'"))
    db_session.flush()
    row = admin.get(CALLS).json()["items"][0]
    assert row["token"]["label"] == "Old key"
    assert row["path"] is None


def test_the_response_carries_no_secret_hash_prefix_or_address(
    admin: TestClient, app_factory: AppFactory
) -> None:
    issued = _issue(admin)
    api = _bearer(app_factory, issued["secret"])
    api.post(CREATE, json=_body())
    raw = admin.get(CALLS).text
    assert issued["secret"] not in raw
    assert issued["token"]["prefix"] not in raw
    for field in ("token_hash", "email", "muna@", "address"):
        assert field not in raw


def test_paging_and_its_bounds(admin: TestClient, db_session: Session) -> None:
    token_id = _issue(admin)["token"]["id"]
    for _ in range(25):
        db_session.add(
            AiPathCall(
                token_id=token_id,
                path_id=None,
                tool="list_fields",
                outcome="listed",
                created_at=clock.now(),
            )
        )
    db_session.flush()
    first = admin.get(CALLS).json()
    assert (len(first["items"]), first["total"]) == (20, 25)
    ids = [r["id"] for r in first["items"]]
    assert ids == sorted(ids, reverse=True)  # same instant: the id breaks the tie
    assert len(admin.get(f"{CALLS}?limit=50&offset=20").json()["items"]) == 5
    assert len(admin.get(f"{CALLS}?limit=1").json()["items"]) == 1
    assert len(admin.get(f"{CALLS}?offset=10000").json()["items"]) == 0
    for query in ("limit=0", "limit=51", "offset=-1", "offset=10001", "limit=x"):
        assert admin.get(f"{CALLS}?{query}").status_code == 422, query


def test_two_statements_whatever_the_number_of_rows(
    admin: TestClient, engine: Engine, db_session: Session
) -> None:
    token_id = _issue(admin)["token"]["id"]

    def statements(rows: int, query: str = "limit=50") -> int:
        for _ in range(rows):
            db_session.add(
                AiPathCall(
                    token_id=token_id,
                    path_id=None,
                    tool="list_fields",
                    outcome="listed",
                    created_at=clock.now(),
                )
            )
        db_session.flush()
        seen: list[str] = []

        def count(*args: Any) -> None:
            seen.append(args[2])

        event.listen(engine, "before_cursor_execute", count)
        try:
            assert admin.get(f"{CALLS}?{query}").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", count)
        return len([s for s in seen if "ai_path_call" in s])

    assert statements(2) == statements(20) == 2
    filtered = f"limit=50&outcome=listed&tool=list_fields&token={token_id}"
    assert statements(0, filtered) == 2


def test_only_an_admin_may_read_the_calls(admin: TestClient, app_factory: AppFactory) -> None:
    secret = _issue(admin)["secret"]
    visitor = client_for(app_factory())
    assert visitor.get(CALLS).status_code == 401
    assert _bearer(app_factory, secret).get(CALLS).status_code == 401
    for email in ("nour@tadrij.example", "layla@tadrij.example"):
        assert _sign_in(app_factory, email).get(CALLS).status_code == 403


def _row(token_id: int, tool: str, outcome: str, **extra: Any) -> AiPathCall:
    return AiPathCall(
        token_id=token_id, path_id=None, tool=tool, outcome=outcome, created_at=clock.now(), **extra
    )


def test_status_change_and_target_show_and_every_tool_and_outcome_lists(
    admin: TestClient, db_session: Session
) -> None:
    token_id = _issue(admin)["token"]["id"]
    db_session.add(
        _row(token_id, "set_path_status", "changed", status_before="draft", status_after="live")
    )
    db_session.add(_row(token_id, "delete_topic", "denied", target="topic:intro"))
    for tool in get_args(Tool):
        db_session.add(_row(token_id, tool, "listed"))
    db_session.flush()
    rows = admin.get(f"{CALLS}?limit=50").json()["items"]
    assert len(rows) == 2 + len(get_args(Tool))
    by_target = {r["target"]: r for r in rows if r["target"]}
    assert by_target["topic:intro"]["outcome"] == "denied"
    status = next(r for r in rows if r["status_after"])
    assert (status["tool"], status["outcome"], status["status_before"]) == (
        "set_path_status",
        "changed",
        "draft",
    )
    assert {r["tool"] for r in rows} == set(get_args(Tool))


def test_filter_by_outcome_tool_and_token(admin: TestClient, db_session: Session) -> None:
    first = _issue(admin, "One")["token"]["id"]
    second = _issue(admin, "Two")["token"]["id"]
    db_session.add_all(
        [
            _row(first, "get_path", "listed"),
            _row(first, "update_path", "changed"),
            _row(second, "update_path", "denied"),
        ]
    )
    db_session.flush()

    def found(query: str) -> list[tuple[str, str]]:
        page = admin.get(f"{CALLS}?{query}").json()
        assert page["total"] == len(page["items"])
        return [(r["tool"], r["outcome"]) for r in page["items"]]

    assert found("outcome=denied") == [("update_path", "denied")]
    assert found("tool=update_path") == [("update_path", "denied"), ("update_path", "changed")]
    assert found(f"token={first}&tool=update_path") == [("update_path", "changed")]
    assert found(f"token={second}&outcome=listed") == []
    for query in ("outcome=bogus", "tool=drop_table", "token=0", "token=x"):
        assert admin.get(f"{CALLS}?{query}").status_code == 422, query


def test_a_retired_list_owners_row_still_lists_and_filters(
    admin: TestClient, db_session: Session
) -> None:
    token_id = _issue(admin)["token"]["id"]
    db_session.add_all(
        [_row(token_id, "list_owners", "listed"), _row(token_id, "get_path", "listed")]
    )
    db_session.flush()
    tools = [r["tool"] for r in admin.get(CALLS).json()["items"]]
    assert sorted(tools) == ["get_path", "list_owners"]
    filtered = admin.get(f"{CALLS}?tool=list_owners")
    assert filtered.status_code == 200
    assert [r["tool"] for r in filtered.json()["items"]] == ["list_owners"]
