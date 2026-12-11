"""Site sections (spec feature 1 `section-settings`): public list, admin API, seed and gate."""

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.site_sections import seed as section_seed
from app.site_sections.models import SiteSection
from tests.conftest import AppFactory, client_for, make_settings, with_csrf

pytest_plugins = ["tests.seo_fixtures"]  # fixtures: seo_client, shell_file

PUBLIC = "/api/site/sections"
ADMIN = "/api/admin/site-sections"
MENU = ["roadmaps", "courses", "live", "calendar", "trainers", "contact", "missing-arabic"]
ALL = [*MENU, "community"]
ENUM_ORDER = [*MENU[:-1], "community", "missing-arabic"]  # `items` follow the key list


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
    return _sign_in(app_factory, "muna@tadrij.example")


def _hide(admin: TestClient, key: str) -> None:
    assert admin.put(f"{ADMIN}/{key}", json={"visible": False}).status_code == 200


def _public(client: TestClient) -> dict[str, Any]:
    body: dict[str, Any] = client.get(PUBLIC).json()
    return body


def test_the_seed_shows_every_section_under_the_frozen_clock(client: TestClient) -> None:
    response = client.get(PUBLIC)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert [(i["key"], i["visible"]) for i in body["items"]] == [(k, True) for k in ENUM_ORDER]
    assert body["nav"] == MENU
    assert all(set(item) == {"key", "visible"} for item in body["items"])


def test_the_seed_changes_nothing_without_a_frozen_clock(
    db_session: Session, admin: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _hide(admin, "courses")
    monkeypatch.setattr(section_seed, "get_settings", lambda: make_settings(app_now=None))
    section_seed.seed(db_session)
    db_session.flush()
    assert db_session.get(SiteSection, "courses") is not None
    assert db_session.get(SiteSection, "courses").visible is False  # type: ignore[union-attr]


def test_hiding_live_hides_the_calendar_and_drops_both_from_the_menu(
    client: TestClient, admin: TestClient
) -> None:
    _hide(admin, "live")
    body = _public(client)
    shown = {i["key"]: i["visible"] for i in body["items"]}
    assert (shown["live"], shown["calendar"], shown["trainers"]) == (False, False, True)
    assert body["nav"] == ["roadmaps", "courses", "trainers", "contact", "missing-arabic"]
    row = {r["key"]: r for r in admin.get(ADMIN).json()["items"]}["calendar"]
    assert (row["visible"], row["effective"], row["requires"]) == (True, False, "live")


def test_the_admin_list_shape_and_order(admin: TestClient) -> None:
    items = admin.get(ADMIN).json()["items"]
    assert [i["key"] for i in items] == ALL
    first = items[0]
    assert set(first) == {
        "key",
        "visible",
        "effective",
        "locked",
        "in_menu",
        "requires",
        "position",
        "updated_at",
        "updated_by",
    }
    assert (first["locked"], first["in_menu"], first["position"]) == (True, True, 1)
    assert items[-1]["in_menu"] is False


def test_a_change_saves_stamps_the_actor_and_logs_once(
    admin: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        response = admin.put(f"{ADMIN}/trainers", json={"visible": False})
        again = admin.put(f"{ADMIN}/trainers", json={"visible": False})
    assert response.status_code == again.status_code == 200
    body = response.json()
    assert (body["key"], body["visible"], body["effective"]) == ("trainers", False, False)
    assert body["updated_by"] == "منى العمري"
    lines = [r.getMessage() for r in caplog.records if "site_section_changed" in r.getMessage()]
    assert len(lines) == 1
    assert lines[0].startswith("admin.site_section_changed section=trainers visible=false actor=")
    assert "@" not in lines[0]


def test_roadmaps_is_locked_and_an_unknown_key_is_404(admin: TestClient) -> None:
    locked = admin.put(f"{ADMIN}/roadmaps", json={"visible": False})
    assert (locked.status_code, locked.json()["code"]) == (409, "section_locked")
    unknown = admin.put(f"{ADMIN}/nope", json={"visible": False})
    assert (unknown.status_code, unknown.json()["code"]) == (404, "section_not_found")
    assert admin.put(f"{ADMIN}/courses", json={"visible": "maybe"}).status_code == 422


def test_the_database_refuses_hidden_roadmaps_and_unknown_keys(db_session: Session) -> None:
    for statement in (
        "UPDATE site_section SET visible = false WHERE key = 'roadmaps'",
        "INSERT INTO site_section (key, visible, position, updated_at) "
        "VALUES ('blog', true, 8, now())",
    ):
        with pytest.raises(IntegrityError), db_session.begin_nested():
            db_session.execute(text(statement))


def test_admin_routes_refuse_visitors_and_other_roles_and_a_missing_token(
    app_factory: AppFactory,
) -> None:
    calls: list[tuple[str, str, dict[str, Any] | None]] = [
        ("GET", ADMIN, None),
        ("PUT", f"{ADMIN}/courses", {"visible": False}),
    ]
    visitor = with_csrf(client_for(app_factory()))
    for method, url, body in calls:
        assert visitor.request(method, url, json=body).status_code == 401
    for email in ("nour@tadrij.example", "layla@tadrij.example"):
        person = _sign_in(app_factory, email)
        for method, url, body in calls:
            assert person.request(method, url, json=body).status_code == 403
    admin = _sign_in(app_factory, "muna@tadrij.example")
    admin.headers.pop("X-CSRF-Token")
    for method, url, body in calls[1:]:
        response = admin.request(method, url, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_admin_writes_are_rate_limited(admin: TestClient) -> None:
    codes = [
        admin.put(f"{ADMIN}/courses", json={"visible": bool(i % 2)}).status_code for i in range(60)
    ]
    assert 429 in codes


def test_a_hidden_section_changes_only_the_row_it_names(
    admin: TestClient, db_session: Session
) -> None:
    _hide(admin, "courses")
    state = {row.key: row.visible for row in db_session.scalars(select(SiteSection)).all()}
    assert state == {k: k not in ("courses",) for k in ALL}


def test_hidden_sections_leave_the_sitemap_and_their_rendered_pages_are_404(
    seo_client: TestClient, db_session: Session
) -> None:
    """The server-rendered side (ADR 0015): the sitemap and `/api/seo/page` honour the switch."""
    assert seo_client.get("/api/seo/page/courses").status_code == 200
    db_session.execute(
        update(SiteSection).where(SiteSection.key.in_(["courses", "live"])).values(visible=False)
    )
    db_session.flush()
    for address in ("courses", "en/courses", "live", "en/calendar"):
        response = seo_client.get(f"/api/seo/page/{address}")
        assert response.status_code == 404, address
        assert response.headers["x-robots-tag"] == "noindex"
    assert seo_client.get("/api/seo/page/trainers").status_code == 200
    home = seo_client.get("/api/seo/page/").text
    assert 'href="/trainers"' in home
    assert 'href="/courses"' not in home and 'href="/live"' not in home
    sitemap = seo_client.get("/api/seo/sitemap.xml").text
    for gone in ("/courses", "/live", "/calendar"):
        assert f"{gone}<" not in sitemap
    assert "/trainers<" in sitemap


def test_hiding_missing_arabic_leaves_the_sitemap_and_its_page_is_404(
    seo_client: TestClient, db_session: Session
) -> None:
    assert seo_client.get("/api/seo/page/missing-arabic").status_code == 200
    assert "/missing-arabic<" in seo_client.get("/api/seo/sitemap.xml").text
    db_session.execute(
        update(SiteSection).where(SiteSection.key == "missing-arabic").values(visible=False)
    )
    db_session.flush()
    assert seo_client.get("/api/seo/page/missing-arabic").status_code == 404
    assert "/missing-arabic<" not in seo_client.get("/api/seo/sitemap.xml").text
