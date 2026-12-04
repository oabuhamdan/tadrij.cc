"""Owner API `PUT /api/owner/paths/{slug}/links` (feature path-links)."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"
DATA = "data-analysis"
URL = f"/api/owner/paths/{WEB}/links"


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


@pytest.fixture
def sign_in(app_factory: AppFactory) -> Callable[[str | None], TestClient]:
    """A client of the app, signed in as the demo person (None stays a visitor)."""
    app = app_factory()

    def make(who: str | None) -> TestClient:
        client = with_csrf(client_for(app))
        if who is not None:
            response = client.post(
                "/api/auth/sign-in",
                json={
                    "email": f"{who}@tadrij.example",
                    "password": get_settings().demo_account_password,
                },
            )
            assert response.status_code == 200, response.text
            with_csrf(client)
        return client

    return make


def _link(kind: str = "link", url: str = "https://example.com/x", **label: str) -> dict[str, Any]:
    return {
        "kind": kind,
        "label": {"ar": label.get("ar", "رابط"), "en": label.get("en", "Link")},
        "url": url,
    }


def _put(client: TestClient, links: list[dict[str, Any]], url: str = URL) -> Any:
    return client.put(url, json={"links": links})


def test_zero_and_ten_links_succeed_and_eleven_is_refused(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    assert _put(layla, []).json() == {"links": []}
    ten = _put(layla, [_link(url=f"https://example.com/{i}") for i in range(10)])
    assert ten.status_code == 200
    assert len(ten.json()["links"]) == 10
    eleven = _put(layla, [_link() for _ in range(11)])
    assert eleven.status_code == 422
    assert set(eleven.json()) == {"code", "message", "fields"}


@pytest.mark.parametrize(
    ("length", "status"), [(80, 200), (81, 422)], ids=["80 characters", "81 characters"]
)
def test_label_length_boundaries(
    sign_in: Callable[[str | None], TestClient], length: int, status: int
) -> None:
    response = _put(sign_in("layla"), [_link(en="x" * length)])
    assert response.status_code == status
    if status == 422:
        assert "links.0.label.en" in response.json()["fields"]


def test_a_blank_label_is_refused(sign_in: Callable[[str | None], TestClient]) -> None:
    response = _put(sign_in("layla"), [_link(ar="   ")])
    assert response.status_code == 422
    assert "links.0.label.ar" in response.json()["fields"]


def test_url_length_boundaries(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    prefix = "https://example.com/"
    ok = _put(layla, [_link(url=prefix + "a" * (2048 - len(prefix)))])
    assert ok.status_code == 200
    too_long = _put(layla, [_link(url=prefix + "a" * (2049 - len(prefix)))])
    assert too_long.status_code == 422
    assert too_long.json()["code"] == "invalid_url"


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/x",
        "https://192.168.0.1/x",
        "https://user:pw@example.com/x",
        "javascript:alert(1)",
    ],
)
def test_unsafe_urls_are_refused_naming_the_row(
    sign_in: Callable[[str | None], TestClient], url: str
) -> None:
    response = _put(sign_in("layla"), [_link(), _link(), _link(url=url)])
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "invalid_url"
    assert body["fields"] == {"links.2.url": "invalid_url"}


@pytest.mark.parametrize(
    ("kind", "good", "bad"),
    [
        ("discord", "https://discord.gg/abc", "https://example.com/abc"),
        ("telegram", "https://t.me/abc", "https://example.com/abc"),
        ("whatsapp", "https://chat.whatsapp.com/abc", "https://example.com/abc"),
        ("github", "https://github.com/tadrij/x", "https://gitlab.com/tadrij/x"),
        ("youtube", "https://youtu.be/abc", "https://vimeo.com/abc"),
    ],
)
def test_each_kind_accepts_only_its_hosts(
    sign_in: Callable[[str | None], TestClient], kind: str, good: str, bad: str
) -> None:
    layla = sign_in("layla")
    assert _put(layla, [_link(kind, good)]).status_code == 200
    refused = _put(layla, [_link(), _link(kind, bad)])
    assert refused.status_code == 422
    assert refused.json()["code"] == "link_host_mismatch"
    assert refused.json()["fields"] == {"links.1.url": "link_host_mismatch"}


def test_kind_link_accepts_any_https_host_and_unknown_kinds_are_refused(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    assert _put(layla, [_link("link", "https://anything.example.org/p")]).status_code == 200
    assert _put(layla, [_link("facebook")]).status_code == 422


def test_order_is_stored_and_reorder_and_delete_work_in_one_call(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    a = _link("github", "https://github.com/a", en="A")
    b = _link("link", "https://example.com/b", en="B")
    c = _link("youtube", "https://youtu.be/c", en="C")
    assert [x["label"]["en"] for x in _put(layla, [a, b, c]).json()["links"]] == ["A", "B", "C"]
    saved = _put(layla, [c, a]).json()["links"]
    assert [x["label"]["en"] for x in saved] == ["C", "A"]
    shown = sign_in(None).get(f"/api/paths/{WEB}/map").json()["links"]
    assert [x["label"]["en"] for x in shown] == ["C", "A"]
    overview = layla.get(f"/api/owner/paths/{WEB}/editor").json()["links"]
    assert overview == shown


def test_unknown_body_fields_are_refused(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    response = layla.put(URL, json={"links": [], "extra": 1})
    assert response.status_code == 422


def test_access_signed_out_student_other_owner_owner_admin(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    assert _put(sign_in(None), []).status_code == 401
    assert _put(sign_in("nour"), []).status_code == 403
    assert _put(sign_in("sara"), []).status_code == 403
    assert _put(sign_in("layla"), []).status_code == 200
    assert _put(sign_in("muna"), []).status_code == 200
    assert _put(sign_in("sara"), [], f"/api/owner/paths/{DATA}/links").status_code == 200


def test_an_admin_gets_404_for_an_unknown_path_and_owner_403(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    missing = "/api/owner/paths/no-such-path/links"
    assert _put(sign_in("muna"), [], missing).status_code == 404
    assert _put(sign_in("layla"), [], missing).status_code == 403


def test_a_write_without_the_csrf_token_is_refused(
    app_factory: AppFactory, sign_in: Callable[[str | None], TestClient]
) -> None:
    layla = sign_in("layla")
    del layla.headers["X-CSRF-Token"]
    assert _put(layla, []).status_code == 403
