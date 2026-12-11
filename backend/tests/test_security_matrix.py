"""Route security matrix: every `/api` route against signed-out, wrong-role, CSRF and ownership.

The routes come from the discovered routers, so a new route is covered without editing this
file, and one whose access policy is not classified below fails `test_every_route_is_classified`.
"""

import json
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete

from app.ai_paths.auth import require_ai_token
from app.auth.policies import require_admin, require_student
from app.core import csrf
from app.core.access import _calls, public
from app.core.discovery import discover_routers
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.path_editor.policy import require_owner, require_path_editor
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"  # owned by layla (trainer)
DATA = "data-analysis"  # owned by sara (trainer)
ERROR_KEYS = {"code", "message", "fields"}
WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")
FORBIDDEN_KEYS = {"password", "password_hash", "hash", "token_hash"}
HASH_MARKERS = ("$argon2", "token_hash", "password_hash")

# Routes that write and skip CSRF. Only a bearer-token route called without a session cookie
# qualifies (core/csrf.py, ADR 0017; test_csrf.py shows the cookie case is still checked).
# Adding an entry needs a reason.
CSRF_EXEMPT: dict[str, str] = {
    "POST /api/ai/paths": "bearer-token route; CSRF applies only when a session cookie is sent",
    "PATCH /api/ai/paths/{slug}": "bearer-token route; CSRF applies only with a session cookie",
    "PUT /api/ai/paths/{slug}/links": "bearer-token route; CSRF applies only with a session cookie",
    "POST /api/ai/paths/{slug}/topics": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "PATCH /api/ai/paths/{slug}/topics/{topic}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "DELETE /api/ai/paths/{slug}/topics/{topic}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "PUT /api/ai/paths/{slug}/topics/{topic}/levels/{depth}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "DELETE /api/ai/paths/{slug}/topics/{topic}/levels/{depth}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "PUT /api/ai/paths/{slug}/topics/{topic}/positions/{depth}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "POST /api/ai/paths/{slug}/topics/{topic}/levels/{depth}/resources": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "PUT /api/ai/paths/{slug}/topics/{topic}/levels/{depth}/resources/{resource_id}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "DELETE /api/ai/paths/{slug}/topics/{topic}/levels/{depth}/resources/{resource_id}": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "PUT /api/ai/paths/{slug}/status": (
        "bearer-token route; CSRF applies only with a session cookie"
    ),
    "POST /api/mcp": "bearer-token route; CSRF applies only when a session cookie is sent",
}

# The role each access policy needs; `student` means any signed-in account (ADR 0006).
POLICY_LEVELS: dict[Callable[..., object], str] = {
    public: "public",
    require_student: "student",
    require_owner: "trainer",
    require_path_editor: "path_editor",
    require_admin: "admin",
    require_ai_token: "ai_token",
}
# Strongest first: a route with several policies is as strict as its strictest one.
LEVEL_ORDER = ("admin", "ai_token", "path_editor", "trainer", "student", "public")


# Every route that is open to visitors. Adding or downgrading a route to `public` must show up
# here, so a guard swapped for `public` fails a test and the change is reviewed on purpose.
PUBLIC_ROUTES = frozenset(
    {
        "POST /api/auth/sign-in",
        "POST /api/auth/sign-out",
        "POST /api/auth/sign-up",
        "POST /api/contact",
        "GET /api/contributions/recent",
        "GET /api/courses",
        "GET /api/courses/paths",
        "GET /api/courses/{slug}",
        "GET /api/csrf",
        "GET /api/fields",
        "GET /api/health",
        "GET /api/landing/stats",
        "GET /api/live/calendar",
        "GET /api/live/paths",
        "GET /api/live/sessions",
        "GET /api/live/sessions/{slug}",
        "GET /api/live/sessions/{slug}/calendar.ics",
        "GET /api/missing-arabic",
        "GET /api/onboarding/goals",
        "GET /api/paths",
        "GET /api/paths/{slug}/contributions",
        "GET /api/paths/{slug}/contributions/overview",
        "GET /api/paths/{slug}/map",
        "GET /api/paths/{slug}/topics/{topic_slug}",
        "GET /api/progress-cards/{token}",
        "GET /api/seo/favicon.svg",
        "GET /api/seo/icons/{name}.png",
        "GET /api/seo/manifest.webmanifest",
        "GET /api/seo/og/path/{slug}.png",
        "GET /api/seo/og/progress/{token}.png",
        "GET /api/seo/og/site.png",
        "GET /api/seo/og/topic/{path_slug}/{topic_slug}.png",
        "GET /api/seo/og/trainer/{slug}.png",
        "GET /api/seo/page/{address}",
        "GET /api/seo/robots.txt",
        "GET /api/seo/sitemap.xml",
        "GET /api/site",
        "GET /api/site/sections",
        "GET /api/time",
        "GET /api/trainers",
        "GET /api/trainers/{slug}",
        "GET /api/viewer",
    }
)


@dataclass(frozen=True)
class Endpoint:
    """One `/api` route and the strictest access level its policies demand."""

    method: str
    path: str
    level: str

    @property
    def is_write(self) -> bool:
        return self.method in WRITE_METHODS

    def url(self, slug: str = WEB) -> str:
        """The path with every parameter filled: `slug` for the path, `1` for ids and numbers."""
        url = self.path
        for name in _parameters(self.path):
            value = slug if name == "slug" else "1" if name in NUMERIC else "x"
            url = url.replace("{" + name + "}", value)
        return url

    def label(self) -> str:
        return f"{self.method} {self.path}"


NUMERIC = {
    "account_id",
    "token_id",
    "contribution_id",
    "report_id",
    "resource_id",
    "student_id",
    "depth",
}


def _parameters(path: str) -> list[str]:
    return [part.split("}")[0] for part in path.split("{")[1:]]


def _level(route: APIRoute) -> str | None:
    """The strictest level among the route's policies, None when one is unknown or none."""
    found = {POLICY_LEVELS[c] for c in _calls(route.dependant) if c in POLICY_LEVELS}
    known = {
        c for c in _calls(route.dependant) if getattr(c, "__name__", "").startswith("require_")
    }
    if not found or any(c not in POLICY_LEVELS for c in known):
        return None
    return next(level for level in LEVEL_ORDER if level in found)


def _routers() -> list[APIRouter]:
    return [csrf.router, *discover_routers()]


def all_endpoints() -> list[Endpoint]:
    """Every method and path under `/api`; an unclassifiable route has level `unknown`."""
    endpoints = []
    for router in _routers():
        for route in router.routes:
            assert isinstance(route, APIRoute)
            level = _level(route) or "unknown"
            for method in sorted(route.methods or ()):
                # OpenAPI writes a `{name:path}` parameter as `{name}`.
                path = re.sub(r"\{(\w+):path\}", r"{\1}", route.path)
                endpoints.append(Endpoint(method, f"/api{path}", level))
    return endpoints


ENDPOINTS = all_endpoints()
IDS = [e.label() for e in ENDPOINTS]


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


@pytest.fixture
def app(app_factory: AppFactory) -> FastAPI:
    return app_factory()


@pytest.fixture
def people(app: FastAPI) -> Iterator[dict[str, TestClient]]:
    """Signed-out, student (nour), trainer of web (layla), trainer of data (sara), admin (muna)."""
    password = get_settings().demo_account_password
    clients = {"visitor": with_csrf(client_for(app))}
    for who, name in (
        ("student", "nour"),
        ("trainer", "layla"),
        ("other_trainer", "sara"),
        ("admin", "muna"),
    ):
        client = with_csrf(client_for(app))
        response = client.post(
            "/api/auth/sign-in", json={"email": f"{name}@tadrij.example", "password": password}
        )
        assert response.status_code == 200, response.text
        clients[who] = with_csrf(client)
    yield clients


def _call(client: TestClient, endpoint: Endpoint, slug: str = WEB) -> "tuple[int, object]":
    body: dict[str, object] | None = {} if endpoint.is_write else None
    response = client.request(endpoint.method, endpoint.url(slug), json=body)
    return response.status_code, _json(response.text)


def _json(text: str) -> object:
    try:
        return json.loads(text)
    except ValueError:
        return text


def _assert_envelope(label: str, status: int, body: object) -> None:
    if status >= 400:
        assert isinstance(body, dict), f"{label}: error body is not JSON"
        assert set(body) == ERROR_KEYS, f"{label}: {sorted(body)}"


def _keys(value: object, skip_fields: bool = False) -> Iterator[str]:
    """Every object key in `value`, except the field names under an error's `fields`."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            if not (skip_fields and key == "fields"):
                yield from _keys(item, skip_fields)
    elif isinstance(value, list):
        for item in value:
            yield from _keys(item, skip_fields)


def _assert_no_secrets(label: str, body: object) -> None:
    text = json.dumps(body).lower()
    assert not any(marker in text for marker in HASH_MARKERS), f"{label}: leaks a hash"
    assert not FORBIDDEN_KEYS & set(_keys(body, skip_fields=True)), f"{label}: secret key"


def test_every_route_is_classified() -> None:
    """A route whose policy this matrix does not know fails here, so it cannot go untested."""
    unknown = [e.label() for e in ENDPOINTS if e.level == "unknown"]
    assert not unknown, f"classify these routes in POLICY_LEVELS: {unknown}"
    assert len(ENDPOINTS) > 100


def test_the_public_routes_are_exactly_the_pinned_ones() -> None:
    """A route made public (or a guard swapped for `public`) fails until PUBLIC_ROUTES says so."""
    public_now = {e.label() for e in ENDPOINTS if e.level == "public"}
    assert public_now == PUBLIC_ROUTES


def test_the_walk_matches_the_openapi_paths(app: FastAPI) -> None:
    """The routes walked here are exactly the ones the app serves."""
    served = {
        (method.upper(), path) for path, item in app.openapi()["paths"].items() for method in item
    }
    assert served == {(e.method, e.path) for e in ENDPOINTS}


@pytest.mark.parametrize(
    "endpoint", [e for e in ENDPOINTS if e.level != "public"], ids=lambda e: e.label()
)
def test_signed_out_is_refused(endpoint: Endpoint, people: dict[str, TestClient]) -> None:
    status, body = _call(people["visitor"], endpoint)
    assert status == 401, endpoint.label()
    assert isinstance(body, dict)
    # A token route answers a visitor, and a session cookie, with the generic token error.
    assert body["code"] == ("invalid_token" if endpoint.level == "ai_token" else "not_signed_in")


def _refused_for(level: str) -> list[str]:
    """People whose role the `level` policy must refuse with 403."""
    return {
        "admin": ["student", "trainer", "other_trainer"],
        "path_editor": ["student"],
        "trainer": ["student"],
    }.get(level, [])


WRONG_ROLE = [(e, who) for e in ENDPOINTS for who in _refused_for(e.level)]


@pytest.mark.parametrize(
    ("endpoint", "who"), WRONG_ROLE, ids=[f"{e.label()} as {w}" for e, w in WRONG_ROLE]
)
def test_a_wrong_role_gets_forbidden(
    endpoint: Endpoint, who: str, people: dict[str, TestClient]
) -> None:
    status, body = _call(people[who], endpoint)
    assert status == 403, f"{endpoint.label()} as {who}: {status}"
    assert isinstance(body, dict)
    assert body["code"] == "forbidden"


TOKEN_ROUTES = [e for e in ENDPOINTS if e.level == "ai_token"]


@pytest.mark.parametrize("endpoint", TOKEN_ROUTES, ids=lambda e: e.label())
def test_a_session_never_opens_a_token_route(
    endpoint: Endpoint, people: dict[str, TestClient]
) -> None:
    """Token routes ignore the session cookie, whoever is signed in (ADR 0017)."""
    for who in ("student", "admin"):
        status, body = _call(people[who], endpoint)
        assert (status, body["code"]) == (401, "invalid_token"), f"{endpoint.label()} as {who}"  # type: ignore[index]


NOT_OWNER = [e for e in ENDPOINTS if e.level == "path_editor"]


@pytest.mark.parametrize("endpoint", NOT_OWNER, ids=lambda e: e.label())
def test_a_trainer_of_another_path_is_refused(
    endpoint: Endpoint, people: dict[str, TestClient]
) -> None:
    """Sara owns `data-analysis`, so she never reaches layla's `web-development` (no oracle)."""
    status, body = _call(people["other_trainer"], endpoint, WEB)
    assert status == 403, endpoint.label()
    assert isinstance(body, dict)
    assert body["code"] == "forbidden"
    own_status, _ = _call(people["other_trainer"], endpoint, DATA)
    assert own_status not in (401, 403), f"{endpoint.label()} refuses the owner"


@pytest.mark.parametrize("endpoint", NOT_OWNER, ids=lambda e: e.label())
def test_an_admin_and_the_owner_pass_the_owner_policy(
    endpoint: Endpoint, people: dict[str, TestClient]
) -> None:
    for who in ("admin", "trainer"):
        status, _ = _call(people[who], endpoint, WEB)
        assert status not in (401, 403), f"{endpoint.label()} refuses {who}"


@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if e.is_write], ids=lambda e: e.label())
def test_a_write_without_the_csrf_header_is_refused(endpoint: Endpoint, app: FastAPI) -> None:
    if endpoint.label() in CSRF_EXEMPT:
        pytest.skip(CSRF_EXEMPT[endpoint.label()])
    bare = client_for(app)
    response = bare.request(endpoint.method, endpoint.url(), json={})
    assert response.status_code == 403, endpoint.label()
    assert response.json()["code"] == "csrf_failed"


def test_csrf_exemptions_name_a_reason_and_a_real_route() -> None:
    labels = {e.label() for e in ENDPOINTS}
    for label, reason in CSRF_EXEMPT.items():
        assert label in labels
        assert reason.strip()


def test_no_response_leaks_a_secret_and_every_error_has_the_envelope(
    people: dict[str, TestClient],
) -> None:
    """Every route called as every person: errors use the envelope, bodies hold no hash."""
    for endpoint in ENDPOINTS:
        if endpoint.method == "POST" and endpoint.path in ("/api/auth/sign-out",):
            continue  # ends the session the next calls need
        for who, client in people.items():
            status, body = _call(client, endpoint)
            label = f"{endpoint.label()} as {who}"
            _assert_envelope(label, status, body)
            _assert_no_secrets(label, body)


def test_unknown_and_wrong_method_responses_use_the_envelope(client: TestClient) -> None:
    with_csrf(client)
    for response in (client.get("/api/nope"), client.delete("/api/health")):
        assert response.status_code in (404, 405)
        assert set(response.json()) == ERROR_KEYS


# List routes with no `limit`: one row per live path, a set an admin curates (reason each).
UNPAGED_LISTS = {
    "/api/contributions/targets": "one row per live path, needed whole by the submit form",
    "/api/courses/paths": "one row per live path with courses, a filter facet",
    "/api/live/calendar": "bounded by `MAX_CALENDAR_ROWS` inside one month",
    "/api/live/paths": "a filter facet capped by `MAX_PATH_FACETS`",
    "/api/site/sections": "the eight fixed public sections",
    "/api/admin/site-sections": "the eight fixed public sections",
}
MAX_PAGE_LIMIT = 100


def _lists(app: FastAPI) -> Iterator[tuple[str, dict[str, Any]]]:
    """Every GET route that returns a list: an array, or an object with `items`."""
    spec = app.openapi()
    schemas = spec["components"]["schemas"]
    for path, item in spec["paths"].items():
        operation = item.get("get")
        if operation is None:
            continue
        schema = (
            operation["responses"].get("200", {}).get("content", {}).get("application/json", {})
        ).get("schema", {})
        properties = schemas.get(schema.get("$ref", "").split("/")[-1], {}).get("properties", {})
        if schema.get("type") == "array" or "items" in properties:
            yield path, operation


def test_every_list_is_paged_with_a_capped_limit(app: FastAPI) -> None:
    for path, operation in _lists(app):
        limits = [p for p in operation.get("parameters", []) if p["name"] == "limit"]
        if not limits:
            assert path in UNPAGED_LISTS, f"{path} returns a list without a `limit`"
            continue
        assert limits[0]["schema"].get("maximum", 10**9) <= MAX_PAGE_LIMIT, path
    assert set(UNPAGED_LISTS) <= {path for path, _ in _lists(app)}
