"""sitemap.xml, robots.txt, favicon and manifest (spec feature `public-html`, crawl files)."""

import json
import logging
import xml.etree.ElementTree as ET
from pathlib import Path as FilePath

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.roadmaps.models import Path
from app.seo import sitemap
from tests.conftest import AppFactory, client_for
from tests.test_courses import _count_statements, _insert_course
from tests.test_live import _new_session
from tests.test_roadmaps import _insert_path
from tests.test_seo_page import _add_topic
from tests.test_trainers import _new_trainer

pytest_plugins = ["tests.seo_fixtures"]  # fixtures: seo_client, shell_file

BASE = "https://tadrij.test"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}


def _urls(client: TestClient) -> list[ET.Element]:
    response = client.get("/api/seo/sitemap.xml")
    assert response.status_code == 200
    return ET.fromstring(  # noqa: S314 - parsing our own output
        response.content
    ).findall("s:url", NS)


def _locs(client: TestClient) -> list[str]:
    return [url.findtext("s:loc", namespaces=NS) or "" for url in _urls(client)]


def test_the_sitemap_lists_every_public_address_in_both_languages(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_course(db_session, slug="seo-course")
    response = seo_client.get("/api/seo/sitemap.xml")
    assert response.headers["content-type"].startswith("application/xml")
    assert response.headers["cache-control"] == "public, max-age=300"
    locs = _locs(seo_client)
    for path in (
        "",
        "/roadmaps",
        "/calendar",
        "/sponsors",
        "/missing-arabic",
        "/privacy",
        "/terms",
        "/roadmaps/web-development",
        "/trainers/layla-haddad",
        "/courses/seo-course",
        "/live/first-github-repo",
    ):
        assert BASE + path in locs or (path == "" and BASE + "/" in locs), path
        assert BASE + "/en" + path in locs, path
    assert len(locs) == len(set(locs))


def test_each_entry_has_alternates_and_paths_carry_lastmod(seo_client: TestClient) -> None:
    by_loc = {url.findtext("s:loc", namespaces=NS): url for url in _urls(seo_client)}
    entry = by_loc[f"{BASE}/en/roadmaps/web-development"]
    alternates = {link.get("hreflang"): link.get("href") for link in entry.findall("x:link", NS)}
    assert alternates == {
        "ar": f"{BASE}/roadmaps/web-development",
        "en": f"{BASE}/en/roadmaps/web-development",
        "x-default": f"{BASE}/roadmaps/web-development",
    }
    assert entry.findtext("s:lastmod", namespaces=NS) == "2026-10-20T14:00:00Z"


def test_the_sitemap_never_lists_anything_that_is_not_public(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="secret-draft", status="draft")
    _insert_course(db_session, slug="draft-course", status="draft")
    _insert_course(db_session, slug="review-course", status="in_review")
    draft_id = db_session.scalars(select(Path.id).where(Path.slug == "secret-draft")).one()
    _new_session(db_session, slug="hidden-session", path_id=draft_id)
    text = seo_client.get("/api/seo/sitemap.xml").text
    for hidden in (
        "secret-draft",
        "draft-course",
        "review-course",
        "hidden-session",
        "mobile-development",
        "dashboard",
        "/my/",
        "owner",
        "admin",
        "sign-in",
        "/p/",
        "topic=",
    ):
        assert hidden not in text, hidden


def test_the_sitemap_costs_the_same_queries_for_few_and_many_rows(
    seo_client: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as few:
        seo_client.get("/api/seo/sitemap.xml")
    for number in range(8):
        _insert_path(db_session, slug=f"map-path-{number}", display_order=100 + number)
        _new_trainer(db_session, slug=f"map-trainer-{number}")
        _insert_course(db_session, slug=f"map-course-{number}")
        _new_session(db_session, slug=f"map-session-{number}")
    with _count_statements(engine) as many:
        seo_client.get("/api/seo/sitemap.xml")
    assert len(many) == len(few) == 6  # five content queries and the sections read (ADR 0015)


def test_the_sitemap_is_capped_with_a_warning(
    seo_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(sitemap, "MAX_URLS", 20)
    with caplog.at_level(logging.WARNING):
        locs = _locs(seo_client)
    assert len(locs) == 20
    assert "sitemap capped" in caplog.text


def test_the_sitemap_is_valid_xml_even_with_a_hostile_origin(
    app_factory: AppFactory, shell_file: FilePath
) -> None:
    client = client_for(
        app_factory(web_shell_url=str(shell_file), public_base_url="https://tadrij.test:8443")
    )
    assert all(loc.startswith("https://tadrij.test:8443") for loc in _locs(client))


def test_robots_txt_disallows_private_areas_and_names_the_sitemap(
    app_factory: AppFactory, shell_file: FilePath
) -> None:
    client = client_for(
        app_factory(web_shell_url=str(shell_file), public_base_url="https://one.test")
    )
    response = client.get("/api/seo/robots.txt")
    assert response.headers["content-type"].startswith("text/plain")
    lines = response.text.splitlines()
    assert lines[0] == "User-agent: *"
    for prefix in ("/api/", "/dashboard", "/my/", "/owner", "/admin", "/onboarding", "/p/"):
        assert f"Disallow: {prefix}" in lines
    for prefix in ("/dashboard", "/my/", "/sign-in", "/invite/", "/p/"):
        assert f"Disallow: /en{prefix}" in lines
    assert response.text.rstrip().splitlines()[-1] == "Sitemap: https://one.test/sitemap.xml"
    other = client_for(
        app_factory(web_shell_url=str(shell_file), public_base_url="https://two.test")
    )
    assert "Sitemap: https://two.test/sitemap.xml" in other.get("/api/seo/robots.txt").text


def test_the_favicon_is_a_valid_svg_of_the_escaped_brand_mark(
    app_factory: AppFactory, seo_client: TestClient
) -> None:
    response = seo_client.get("/api/seo/favicon.svg")
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert response.headers["cache-control"] == "public, max-age=86400"
    root = ET.fromstring(  # noqa: S314 - parsing our own output
        response.content
    )
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.findtext("{http://www.w3.org/2000/svg}text") == "م"
    tricky = client_for(app_factory(brand_mark="<&"))
    parsed = ET.fromstring(  # noqa: S314 - parsing our own output
        tricky.get("/api/seo/favicon.svg").content
    )
    assert parsed.findtext("{http://www.w3.org/2000/svg}text") == "<&"


def test_the_manifest_names_the_brand_and_lists_the_icons(seo_client: TestClient) -> None:
    response = seo_client.get("/api/seo/manifest.webmanifest")
    assert response.headers["cache-control"] == "public, max-age=86400"
    manifest = json.loads(response.text)
    assert manifest["name"] == manifest["short_name"] == "تدريج"
    assert (manifest["lang"], manifest["dir"]) == ("ar", "rtl")
    assert (manifest["start_url"], manifest["display"]) == ("/", "standalone")
    assert manifest["theme_color"] == "#0E6B6B"
    assert [icon["src"] for icon in manifest["icons"]] == [
        "/android-chrome-192x192.png",
        "/android-chrome-512x512.png",
    ]


@pytest.mark.parametrize(
    "path",
    [
        "/api/seo/sitemap.xml",
        "/api/seo/robots.txt",
        "/api/seo/favicon.svg",
        "/api/seo/manifest.webmanifest",
    ],
)
def test_crawl_files_are_public(seo_client: TestClient, path: str) -> None:
    assert seo_client.get(path).status_code == 200


def test_the_sitemap_lists_topic_pages_of_live_paths_only_in_both_languages(
    seo_client: TestClient, db_session: Session
) -> None:
    live = _insert_path(db_session, slug="map-live")
    _add_topic(db_session, live, "arrays", 1)
    _add_topic(db_session, live, "a-fork", 2, kind="fork")
    _add_topic(db_session, live, "a-milestone", 3, kind="milestone")
    for slug, status in (("map-draft", "draft"), ("map-soon", "coming_soon")):
        _add_topic(db_session, _insert_path(db_session, slug=slug, status=status), "hidden-one", 1)
    by_loc = {url.findtext("s:loc", namespaces=NS): url for url in _urls(seo_client)}
    entry = by_loc[f"{BASE}/en/roadmaps/map-live/arrays"]
    assert f"{BASE}/roadmaps/map-live/arrays" in by_loc
    alternates = {link.get("hreflang"): link.get("href") for link in entry.findall("x:link", NS)}
    assert alternates["ar"] == f"{BASE}/roadmaps/map-live/arrays"
    assert entry.findtext("s:lastmod", namespaces=NS)
    text = "".join(str(loc) for loc in by_loc)
    for hidden in ("a-fork", "a-milestone", "hidden-one", "contributions"):
        assert hidden not in text


def test_the_sitemap_trims_topic_pages_first_when_it_hits_the_cap(
    seo_client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add_topic(db_session, _insert_path(db_session, slug="map-cap"), "arrays", 1)
    full = _locs(seo_client)
    monkeypatch.setattr(sitemap, "MAX_URLS", len(full) - 2)
    trimmed = _locs(seo_client)
    assert f"{BASE}/roadmaps/map-cap/arrays" not in trimmed
    assert f"{BASE}/roadmaps/map-cap" in trimmed
