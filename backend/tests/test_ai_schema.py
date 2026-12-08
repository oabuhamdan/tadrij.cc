"""Spec feature 5 `ai-schema`: the JSON schema of `create_path` states the real limits, the
descriptions state the rules, and a draft can carry audience, hours, cover and links.

The limit walk reads every limit from the generated schema, so a schema that drifts from the
validation (or a new field that is not covered here) fails a test.
"""

import copy
import json
import re
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.ai_paths import mcp_tools
from app.ai_paths.create_schemas import AiPathCreateBody
from app.auth.models import Account
from app.core.media import MAX_URL_LENGTH
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_ai_create import _body, _level, _resource, _t, _topic

SETTING = "/api/admin/ai-paths/setting"
TOKENS = "/api/admin/ai-paths/tokens"
CREATE = "/api/ai/paths"
ADMIN_PATHS = "/api/admin/paths"
SCHEMA = AiPathCreateBody.model_json_schema()
URL_BASE = "https://example.com/"
Spec = tuple[tuple[str | int, ...], str, int]


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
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


@pytest.fixture
def api(admin: TestClient, app_factory: AppFactory) -> TestClient:
    response = admin.post(TOKENS, json={"label": "Claude", "expires_in_days": 30})
    client = client_for(app_factory(ai_paths_per_minute=600))
    client.headers["Authorization"] = f"Bearer {response.json()['secret']}"
    return client


# ---- the schema walk -------------------------------------------------------------------------


def _resolve(node: dict[str, Any]) -> dict[str, Any]:
    """The node with `$ref` followed and a nullable `anyOf` reduced to its non-null branch."""
    if "$ref" in node:
        return _resolve(SCHEMA["$defs"][node["$ref"].rsplit("/", 1)[1]])
    for branch in node.get("anyOf", []):
        if branch.get("type") != "null":
            return _resolve(branch)
    return node


def _walk(node: dict[str, Any], path: tuple[str | int, ...] = ()) -> Iterator[Spec]:
    """Yield (position, kind, limit) for every bounded string, integer and array of the schema."""
    node = _resolve(node)
    if node.get("type") == "object":
        for name, child in node["properties"].items():
            yield from _walk(child, (*path, name))
    elif node.get("type") == "array":
        if "maxItems" in node:
            yield path, "items", node["maxItems"]
        yield from _walk(node["items"], (*path, 0))
    elif node.get("type") == "string" and "maxLength" in node:
        yield path, "text", node["maxLength"]
    elif node.get("type") == "integer":
        yield path, "min", node["minimum"]
        yield path, "max", node["maximum"]


SPECS = [spec for spec in _walk(SCHEMA) if spec[0] != ("topics",) and spec[0] != ("field",)]


def _ids(spec: Spec) -> str:
    return f"{'.'.join(map(str, spec[0]))}-{spec[1]}"


def _full_body() -> dict[str, Any]:
    """A valid body with every optional key present once, so every walked position exists."""
    resource = _resource(
        meta=_t("2 h"),
        about=_t("About"),
        steps=[_t("Step")],
        links=[{"label": _t("More"), "url": "https://example.com/more"}],
        done_when=_t("Done"),
        tip=_t("Tip"),
    )
    return _body(
        audience="beginner",
        hours={"essentials": 5, "practitioner": 10, "mastery": 20},
        cover_url="covers/rust.webp",
        links=[{"kind": "link", "label": _t("Chat"), "url": "https://example.com/chat"}],
        topics=[_topic("start", levels=[_level(resources=[resource])])],
    )


def _at(body: Any, path: tuple[str | int, ...]) -> Any:
    for step in path:
        body = body[step]
    return body


def _set(body: dict[str, Any], path: tuple[str | int, ...], value: Any) -> None:
    _at(body, path[:-1])[path[-1]] = value


def _text(path: tuple[str | int, ...], length: int) -> str:
    """A valid text of `length`; a url or cover keeps a real host."""
    if path[-1] in ("url", "cover_url"):
        return URL_BASE + "a" * (length - len(URL_BASE))
    return "a" * length


def _grown(body: dict[str, Any], path: tuple[str | int, ...], count: int) -> None:
    """Grow the list at `path` to `count` items by copying its first."""
    items = _at(body, path)
    items.extend(copy.deepcopy(items[0]) for _ in range(count - len(items)))


@pytest.mark.parametrize("spec", [s for s in SPECS if s[1] == "text"], ids=_ids)
def test_a_text_one_over_its_schema_limit_is_refused(api: TestClient, spec: Spec) -> None:
    path, _, limit = spec
    body = _full_body()
    _set(body, path, _text(path, limit + 1))
    response = api.post(CREATE, json=body)
    assert response.status_code == 422, path
    assert response.json()["fields"], path


@pytest.mark.parametrize("spec", [s for s in SPECS if s[1] in ("min", "max")], ids=_ids)
def test_a_number_beyond_its_schema_range_is_refused(api: TestClient, spec: Spec) -> None:
    path, kind, limit = spec
    body = _full_body()
    _set(body, path, limit - 1 if kind == "min" else limit + 1)
    assert api.post(CREATE, json=body).status_code == 422, path


@pytest.mark.parametrize("spec", [s for s in SPECS if s[1] == "items"], ids=_ids)
def test_a_list_one_over_its_schema_bound_is_refused(api: TestClient, spec: Spec) -> None:
    path, _, limit = spec
    body = _full_body()
    _grown(body, path, limit + 1)
    assert api.post(CREATE, json=body).status_code == 422, path


def test_every_value_at_its_schema_limit_is_accepted(api: TestClient) -> None:
    body = _full_body()
    media = get_settings().media_base_url
    for path, _kind, limit in sorted(
        (s for s in SPECS if s[1] == "items"), key=lambda s: len(s[0])
    ):
        _grown(body, path, limit)
    for path, kind, limit in SPECS:
        if kind == "text":
            value = _text(path, limit)
            if path[-1] == "cover_url":
                value = media + "/" + "a" * (limit - len(media) - 1)
            _set(body, path, value)
        elif kind == "max":
            _set(body, path, limit)
    for essentials in ("essentials", "practitioner", "mastery"):
        assert body["hours"][essentials] == 2000
    response = api.post(CREATE, json=body)
    assert response.status_code == 201, response.text


def test_the_lower_bounds_are_accepted(api: TestClient) -> None:
    body = _full_body()
    body["hours"] = {"essentials": 1, "practitioner": 1, "mastery": 1}
    body["topics"][0]["levels"][0]["hours"] = 1
    assert api.post(CREATE, json=body).status_code == 201


def test_a_text_padded_past_the_limit_before_trimming_is_still_trimmed(
    api: TestClient, db_session: Session
) -> None:
    body = _full_body()
    body["title"]["en"] = f"  {'a' * 120}   "
    body["topics"][0]["levels"][0]["summary"]["en"] = " " * 200 + "x" * 300 + " " * 200
    response = api.post(CREATE, json=body)
    assert response.status_code == 201, response.text
    path = db_session.scalars(
        select(Path).where(Path.slug == response.json()["path"]["slug"])
    ).one()
    assert path.title_en == "a" * 120


def test_topics_are_bounded_at_thirty(api: TestClient) -> None:
    bound = SCHEMA["properties"]["topics"]
    assert (bound["minItems"], bound["maxItems"]) == (1, 30)
    chain = [_topic(f"t{i}", f"t{i - 1}" if i else None, levels=[]) for i in range(31)]
    assert api.post(CREATE, json=_body(topics=chain[:30])).status_code == 201
    assert api.post(CREATE, json=_body(topics=chain)).status_code == 422


def test_the_ref_pattern_is_in_the_schema_and_enforced(api: TestClient) -> None:
    pattern = _resolve(SCHEMA["properties"]["topics"])["items"]
    ref = _resolve(pattern)["properties"]["ref"]["pattern"]
    assert re.fullmatch(ref, "a" * 32) and not re.fullmatch(ref, "a" * 33)
    assert api.post(CREATE, json=_body(topics=[_topic("a" * 32)])).status_code == 201
    assert api.post(CREATE, json=_body(topics=[_topic("a" * 33)])).status_code == 422


def test_no_text_shows_a_raw_guard_limit() -> None:
    raw = {int(n) for n in re.findall(r'"maxLength": (\d+)', json.dumps(SCHEMA))}
    assert not raw & {1000, 2000, 4096}
    tool = next(t for t in mcp_tools.TOOLS.values() if t.name == "create_path")
    assert tool.input_schema == SCHEMA


def test_the_numbers_in_the_tool_description_are_schema_limits() -> None:
    limits: set[int] = set()
    for node in (*SCHEMA["$defs"].values(), SCHEMA):
        stack = [node]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                limits.update(
                    v
                    for k, v in item.items()
                    if k in ("maxLength", "maxItems", "maximum") and isinstance(v, int)
                )
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
    mentioned = {int(n) for n in re.findall(r"\b\d\.\.(\d+)", mcp_tools.CREATE_PATH_DESCRIPTION)}
    ref = SCHEMA["$defs"]["AiTopicBody"]["properties"]["ref"]["pattern"]
    limits.add(int(re.search(r"\{1,(\d+)\}", ref).group(1)))  # type: ignore[union-attr]
    assert mentioned <= limits
    assert {120, 400, 300, 200, 160, 500, 80, 2000, 30, 10, 8, 3, 32} <= mentioned
    assert str(MAX_URL_LENGTH) in mcp_tools.CREATE_PATH_DESCRIPTION


# ---- the rules in the descriptions -----------------------------------------------------------


def test_the_descriptions_state_meta_field_and_url_repeat() -> None:
    description = mcp_tools.CREATE_PATH_DESCRIPTION
    assert "duration or format" in description and "not a description" in description
    assert "closest" in description and "never invent a slug" in description
    assert "may be used by several resources" in description
    schema = json.dumps(SCHEMA)
    assert "closest one" in schema and "Self-paced" in schema and "no uniqueness" in schema


def test_the_same_resource_url_may_repeat_across_levels_and_resources(api: TestClient) -> None:
    same = _resource(url="https://example.com/same")
    topic = _topic("start", levels=[_level(resources=[same, same]), _level(resources=[same])])
    assert (
        api.post(
            CREATE,
            json=_body(topics=[topic, _topic("next", "start", levels=[_level(resources=[same])])]),
        ).status_code
        == 201
    )


# ---- path-level fields -----------------------------------------------------------------------


def test_a_path_made_with_audience_and_hours_can_go_live_with_nothing_else(
    api: TestClient, admin: TestClient
) -> None:
    body = _body(
        audience="intermediate",
        hours={"essentials": 5, "practitioner": 10, "mastery": 20},
        cover_url="covers/rust.webp",
        links=[{"kind": "github", "label": _t("Code"), "url": "https://github.com/rust-lang"}],
    )
    created = api.post(CREATE, json=body)
    assert created.status_code == 201, created.text
    slug = created.json()["path"]["slug"]
    assert created.json()["path"]["status"] == "draft"
    live = admin.patch(f"{ADMIN_PATHS}/{slug}", json={"status": "live"})
    assert live.status_code == 200, live.text
    row = live.json()
    assert (row["audience"], row["hours"]["mastery"], row["cover_url"].endswith("rust.webp")) == (
        "intermediate",
        20,
        True,
    )
    detail = api.get(f"/api/ai/paths/{slug}").json()
    assert detail["links"][0]["url"] == "https://github.com/rust-lang"


def test_without_audience_and_hours_going_live_is_409(api: TestClient, admin: TestClient) -> None:
    slug = api.post(CREATE, json=_body()).json()["path"]["slug"]
    refused = admin.patch(f"{ADMIN_PATHS}/{slug}", json={"status": "live"})
    assert refused.status_code == 409 and refused.json()["code"] == "path_incomplete"


@pytest.mark.parametrize(
    ("changes", "code", "key"),
    [
        ({"hours": {"essentials": 9, "practitioner": 3, "mastery": 20}}, "invalid_hours", "hours"),
        ({"hours": {"essentials": 0, "practitioner": 3, "mastery": 20}}, "invalid_hours", "hours"),
        (
            {"hours": {"essentials": 1, "practitioner": 3, "mastery": 2001}},
            "invalid_hours",
            "hours",
        ),
        ({"cover_url": "http://example.com/a.png"}, "validation_error", "cover_url"),
        ({"cover_url": "https://evil.example.org/a.png"}, "validation_error", "cover_url"),
        ({"audience": "expert"}, "validation_error", "audience"),
        (
            {"links": [{"kind": "link", "label": _t(), "url": "http://example.com/x"}]},
            "invalid_url",
            "links.0.url",
        ),
        (
            {"links": [{"kind": "github", "label": _t(), "url": "https://example.com/x"}]},
            "link_host_mismatch",
            "links.0.url",
        ),
    ],
)
def test_a_bad_path_field_is_refused_and_nothing_is_saved(
    api: TestClient, db_session: Session, changes: dict[str, Any], code: str, key: str
) -> None:
    before = db_session.scalar(select(func.count()).select_from(Path))
    response = api.post(CREATE, json=_body(**changes))
    assert response.status_code == 422, response.text
    assert response.json()["code"] == code
    assert list(response.json()["fields"]) == [key]
    assert db_session.scalar(select(func.count()).select_from(Path)) == before


def test_status_and_owner_stay_out_of_create_and_the_owner_is_the_issuer(
    api: TestClient, db_session: Session
) -> None:
    assert api.post(CREATE, json=_body(status="live")).status_code == 422
    assert api.post(CREATE, json=_body(owner="x")).status_code == 422
    slug = api.post(CREATE, json=_body(audience="beginner")).json()["path"]["slug"]
    path = db_session.scalars(select(Path).where(Path.slug == slug)).one()
    account = db_session.scalars(
        select(Account).where(Account.email == "muna@tadrij.example")
    ).one()
    assert (path.status, path.audience) == ("draft", "beginner")
    assert path.owner_id is not None and account.id is not None
