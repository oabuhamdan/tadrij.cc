"""GET /api/seo/page/...: public pages as real HTML (spec feature `public-html`, ADR 0011)."""

import logging
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path as FilePath
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core import clock
from app.path_editor.topics_service import slugify
from app.roadmap_map.models import LevelOutcome, Resource, TopicLevel
from app.roadmaps.models import Path, Topic
from app.roadmaps.reserved import RESERVED_TOPIC_SLUG
from tests.conftest import AppFactory, client_for, with_csrf
from tests.seo_support import json_ld_blocks, link, read_page
from tests.test_admin_paths import _signed_in
from tests.test_contributions_community import _make as _contribute
from tests.test_courses import _count_statements, _insert_course
from tests.test_live import _new_session
from tests.test_roadmaps import _insert_path
from tests.test_trainers import _new_trainer

pytest_plugins = ["tests.seo_fixtures"]  # fixtures: seo_client, shell_file, advance_clock

PAGE = "/api/seo/page"
WEB = "web-development"
BASE = "https://tadrij.test"
HOSTILE = "</title></script><script>alert(1)</script>\"'&<!--"
Advance = Callable[[timedelta], None]


def _topics(db: Session, slug: str = WEB) -> list[Topic]:
    return list(
        db.scalars(
            select(Topic)
            .join(Path, Path.id == Topic.path_id)
            .where(Path.slug == slug, Topic.kind == "topic")
            .order_by(Topic.step, Topic.step_position)
        )
    )


def _add_topic(db: Session, path: Path, slug: str, step: int, **overrides: Any) -> Topic:
    values: dict[str, Any] = {
        "path_id": path.id,
        "slug": slug,
        "title_ar": "محطة",
        "title_en": "Stop",
        "short_title_ar": "م",
        "short_title_en": "S",
        "step": step,
        "step_position": 1,
    } | overrides
    topic = Topic(**values)
    db.add(topic)
    db.flush()
    return topic


def test_a_live_path_page_is_arabic_html_with_head_and_summary(
    seo_client: TestClient, db_session: Session
) -> None:
    response = seo_client.get(f"{PAGE}/roadmaps/{WEB}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    page = read_page(response.text)
    assert page.html_attrs == {"lang": "ar", "dir": "rtl"}
    assert 1 <= len(page.title) <= 70 and page.title.endswith(" · تدريج")
    assert "placeholder" not in response.text
    assert 1 <= len(page.metas["description"]) <= 160
    assert link(page, "canonical") == f"{BASE}/roadmaps/{WEB}"
    assert link(page, "alternate", "ar") == f"{BASE}/roadmaps/{WEB}"
    assert link(page, "alternate", "en") == f"{BASE}/en/roadmaps/{WEB}"
    assert link(page, "alternate", "x-default") == f"{BASE}/roadmaps/{WEB}"
    assert page.metas["og:type"] == "website" and page.metas["og:locale"] == "ar_AR"
    assert page.metas["og:url"] == f"{BASE}/roadmaps/{WEB}"
    assert page.metas["twitter:card"] == "summary_large_image"
    assert page.metas["og:image"].startswith(f"{BASE}/api/seo/og/path/{WEB}.png?lang=ar")
    assert len(page.headings) == 1
    stops = [topic.title_ar for topic in _topics(db_session)]
    assert [item.split(" - ")[0] for item in page.list_items[-len(stops) :]] == stops


def test_the_head_has_three_icon_sizes_one_manifest_and_one_touch_icon(
    seo_client: TestClient,
) -> None:
    page = read_page(seo_client.get(f"{PAGE}/roadmaps").text)
    rels = [item.get("rel") for item in page.links]
    assert rels.count("icon") == 3
    for rel in ("manifest", "apple-touch-icon"):
        assert rels.count(rel) == 1


def test_the_english_page_is_ltr_with_its_own_canonical(seo_client: TestClient) -> None:
    page = read_page(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}").text)
    assert page.html_attrs == {"lang": "en", "dir": "ltr"}
    assert page.title.endswith(" · Tadrij")
    assert link(page, "canonical") == f"{BASE}/en/roadmaps/{WEB}"
    assert page.metas["og:locale"] == "en_US"
    assert page.metas["og:locale:alternate"] == "ar_AR"


@pytest.mark.parametrize("prefix", ["", "en/"])
@pytest.mark.parametrize(
    "address",
    [
        "",
        "roadmaps",
        "trainers",
        "trainers/layla-haddad",
        "courses",
        "live",
        "live/first-github-repo",
        "calendar",
        "contact",
        "sponsors",
        "missing-arabic",
        "privacy",
        "terms",
    ],
)
def test_every_public_page_kind_renders(seo_client: TestClient, prefix: str, address: str) -> None:
    full = (prefix + address).rstrip("/") if address else prefix.rstrip("/")
    response = seo_client.get(f"{PAGE}/{full}")
    assert response.status_code == 200, full
    page = read_page(response.text)
    assert len(page.headings) == 1 and page.title and len(page.title) <= 70
    assert page.metas["description"]


def test_a_seeded_course_page_renders(seo_client: TestClient, db_session: Session) -> None:
    _insert_course(db_session, slug="seo-course")
    page = read_page(seo_client.get(f"{PAGE}/courses/seo-course").text)
    assert page.headings == ["ت"] and "Lessons" not in page.title


def test_a_topic_query_answers_with_the_topic_pages_content_and_canonical(
    seo_client: TestClient, db_session: Session
) -> None:
    topic = _topics(db_session)[1]
    response = seo_client.get(f"{PAGE}/en/roadmaps/{WEB}?topic={topic.slug}")
    page = read_page(response.text)
    assert response.status_code == 200
    assert page.headings == [topic.title_en]
    assert page.title.startswith(f"{topic.title_en} · ")
    own = f"{BASE}/en/roadmaps/{WEB}/{topic.slug}"
    assert link(page, "canonical") == own
    assert link(page, "alternate", "ar") == f"{BASE}/roadmaps/{WEB}/{topic.slug}"
    assert (
        own
        == read_page(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}/{topic.slug}").text).metas["og:url"]
    )


def test_the_path_page_links_its_topics_to_their_own_pages(
    seo_client: TestClient, db_session: Session
) -> None:
    page = read_page(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}").text)
    for topic in _topics(db_session):
        assert f"/en/roadmaps/{WEB}/{topic.slug}" in page.hrefs
    assert not any("?topic=" in href for href in page.hrefs)


def test_a_topic_that_does_not_exist_is_a_404_and_a_malformed_one_is_ignored(
    seo_client: TestClient,
) -> None:
    assert seo_client.get(f"{PAGE}/roadmaps/{WEB}?topic=no-such-topic").status_code == 404
    for malformed in ("Bad Topic!", "intro\n"):  # a trailing newline is not part of a slug
        ignored = seo_client.get(f"{PAGE}/roadmaps/{WEB}", params={"topic": malformed})
        assert ignored.status_code == 200
        assert link(read_page(ignored.text), "canonical") == f"{BASE}/roadmaps/{WEB}"


@pytest.mark.parametrize(
    "address",
    [
        "roadmaps/no-such-path",
        "roadmaps/Bad_Slug",
        "roadmaps/" + "a" * 65,
        "roadmaps/web-development/extra",
        "roadmaps//x",
        "nothing-here",
        "dashboard",
        "en/en",
        "roadmaps/mobile-development",  # coming soon
        "trainers/no-such-trainer",
        "courses/no-such-course",
        "live/no-such-session",
        "p/sometoken",
        "x" * 300,
    ],
)
def test_unknown_malformed_and_coming_soon_addresses_are_404_noindex(
    seo_client: TestClient, address: str
) -> None:
    response = seo_client.get(f"{PAGE}/{address}")
    assert response.status_code == 404
    page = read_page(response.text)
    assert page.metas["robots"] == "noindex"
    assert response.headers["x-robots-tag"] == "noindex"
    expected = (
        "Page not found · Tadrij" if address.startswith("en/") else "الصفحة غير موجودة · تدريج"
    )
    assert page.title == expected
    assert not [item for item in page.links if item.get("rel") in ("canonical", "alternate")]
    assert "mobile" not in response.text.lower().replace("tadrij", "")


def test_a_draft_path_and_unpublished_courses_are_410(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="secret-draft", status="draft", title_en="Hidden plan")
    _insert_course(db_session, slug="draft-course", status="draft", title_en="Hidden course")
    _insert_course(db_session, slug="review-course", status="in_review")
    for address in ("roadmaps/secret-draft", "courses/draft-course", "courses/review-course"):
        response = seo_client.get(f"{PAGE}/{address}")
        assert response.status_code == 410
        assert read_page(response.text).metas["robots"] == "noindex"
        assert "Hidden" not in response.text
    english = read_page(seo_client.get(f"{PAGE}/en/roadmaps/secret-draft").text)
    assert english.title == "Page unavailable · Tadrij"


def test_draft_and_coming_soon_content_never_reaches_a_list_or_a_session_page(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="secret-draft", status="draft", title_en="Hidden plan")
    _insert_course(db_session, slug="draft-course", status="draft", title_en="Hidden course")
    draft_id = db_session.scalars(select(Path.id).where(Path.slug == "secret-draft")).one()
    _new_session(db_session, slug="hidden-session", path_id=draft_id, title_en="Hidden session")
    for address in ("en", "en/roadmaps", "en/courses", "en/live", "en/trainers/layla-haddad"):
        assert "Hidden" not in seo_client.get(f"{PAGE}/{address}").text
    assert seo_client.get(f"{PAGE}/live/hidden-session").status_code == 404


def test_an_admin_setting_a_path_to_draft_turns_200_into_410(
    app_factory: AppFactory,
    shell_file: FilePath,
    advance_clock: Advance,
) -> None:
    app = app_factory(web_shell_url=str(shell_file))
    admin = _signed_in(lambda **_: app, "muna@tadrij.example")
    assert admin.get(f"{PAGE}/roadmaps/{WEB}").status_code == 200
    changed = admin.patch(f"/api/admin/paths/{WEB}", json={"status": "draft"})
    assert changed.status_code == 200, changed.text
    advance_clock(timedelta(seconds=31))
    assert admin.get(f"{PAGE}/roadmaps/{WEB}").status_code == 410


def test_structured_data_per_page_kind(seo_client: TestClient, db_session: Session) -> None:
    _insert_course(db_session, slug="seo-course")
    home = json_ld_blocks(seo_client.get(f"{PAGE}/en").text)
    assert {block["@type"] for block in home} == {"WebSite", "Organization"}
    assert home[1]["logo"] == f"{BASE}/logo.png"
    assert json_ld_blocks(seo_client.get(f"{PAGE}/roadmaps").text) == []

    path = json_ld_blocks(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}").text)
    assert [block["@type"] for block in path] == ["BreadcrumbList"]
    names = [item["name"] for item in path[0]["itemListElement"]]
    assert names[0] == "Home" and names[1] == "Roadmaps"

    course = json_ld_blocks(seo_client.get(f"{PAGE}/courses/seo-course").text)
    assert [block["@type"] for block in course] == ["BreadcrumbList", "Course"]
    assert course[1]["provider"]["name"] == "تدريج"

    trainer = json_ld_blocks(seo_client.get(f"{PAGE}/en/trainers/layla-haddad").text)
    assert [block["@type"] for block in trainer] == ["BreadcrumbList", "Person"]
    assert trainer[1]["jobTitle"]

    session = json_ld_blocks(seo_client.get(f"{PAGE}/live/first-github-repo").text)
    assert [block["@type"] for block in session] == ["BreadcrumbList"]


def test_hostile_titles_cannot_break_out_of_the_head_a_script_or_the_body(
    seo_client: TestClient, db_session: Session
) -> None:
    path = _insert_path(
        db_session, slug="hostile", title_ar=HOSTILE, title_en=HOSTILE, summary_en=HOSTILE
    )
    _add_topic(db_session, path, "bad-topic", 1, title_en=HOSTILE, title_ar=HOSTILE)
    _new_trainer(db_session, slug="hostile-trainer", name_en=HOSTILE, role_en=HOSTILE)
    _insert_course(db_session, slug="hostile-course", title_en=HOSTILE)
    for address in (
        "en/roadmaps/hostile",
        "en/roadmaps/hostile?topic=bad-topic",
        "en/trainers/hostile-trainer",
        "en/courses/hostile-course",
        "en/roadmaps",
        "en/trainers",
    ):
        response = seo_client.get(f"{PAGE}/{address}")
        assert response.status_code == 200, address
        text = response.text
        assert "<script>alert" not in text and "</script><script" not in text
        assert "</title></script" not in text and "<!--" not in text.replace("<!--tadrij", "")
        blocks = json_ld_blocks(text)  # parses, and holds no `</`
        page = read_page(text)
        assert page.script_count == 1 + len(blocks)  # the shell's boot script plus our blocks
        assert len(page.headings) == 1 and len(page.title) <= 70
    parsed = json_ld_blocks(seo_client.get(f"{PAGE}/en/roadmaps/hostile").text)
    crumb = parsed[0]["itemListElement"][-1]["name"]
    assert crumb == HOSTILE  # the data survives escaping intact


def test_verification_tags_appear_on_the_two_home_pages_only_and_only_when_set(
    app_factory: AppFactory, shell_file: FilePath
) -> None:
    both = client_for(
        app_factory(
            web_shell_url=str(shell_file),
            google_site_verification="g-token_1",
            bing_site_verification="B1NG",
        )
    )
    for address in ("", "en"):
        metas = read_page(both.get(f"{PAGE}/{address}").text).metas
        assert metas["google-site-verification"] == "g-token_1"
        assert metas["msvalidate.01"] == "B1NG"
    for address in ("roadmaps", "en/roadmaps", f"roadmaps/{WEB}", "contact"):
        metas = read_page(both.get(f"{PAGE}/{address}").text).metas
        assert "google-site-verification" not in metas and "msvalidate.01" not in metas
    google_only = client_for(
        app_factory(web_shell_url=str(shell_file), google_site_verification="only-g")
    )
    metas = read_page(google_only.get(f"{PAGE}/").text).metas
    assert metas["google-site-verification"] == "only-g" and "msvalidate.01" not in metas
    none = read_page(client_for(app_factory(web_shell_url=str(shell_file))).get(f"{PAGE}/").text)
    assert "google-site-verification" not in none.metas


def test_a_shell_without_a_marker_is_a_503_envelope(
    app_factory: AppFactory, tmp_path: FilePath, caplog: pytest.LogCaptureFixture
) -> None:
    broken = tmp_path / "broken.html"
    broken.write_text("<html><head><!--tadrij:head--></head><body></body></html>")
    client = client_for(app_factory(web_shell_url=str(broken)))
    with caplog.at_level(logging.ERROR):
        response = client.get(f"{PAGE}/roadmaps")
    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"
    assert "lacks a marker" in caplog.text


def test_an_unreachable_shell_is_a_503_and_its_credentials_are_never_logged(
    app_factory: AppFactory, caplog: pytest.LogCaptureFixture
) -> None:
    client = client_for(
        app_factory(web_shell_url="http://deploy:s3cret-pass@127.0.0.1:9/index.html?token=abc")
    )
    with caplog.at_level(logging.ERROR):
        response = client.get(f"{PAGE}/")
    assert response.status_code == 503
    assert "127.0.0.1" in caplog.text
    assert "s3cret-pass" not in caplog.text and "token=abc" not in caplog.text


def test_a_vanished_shell_keeps_serving_the_last_good_copy(
    seo_client: TestClient,
    shell_file: FilePath,
    advance_clock: Advance,
) -> None:
    assert seo_client.get(f"{PAGE}/roadmaps").status_code == 200
    shell_file.unlink()
    advance_clock(timedelta(seconds=31))
    assert seo_client.get(f"{PAGE}/contact").status_code == 200


def test_the_same_page_twice_costs_no_extra_queries_and_etag_gives_304(
    seo_client: TestClient, engine: Engine
) -> None:
    with _count_statements(engine) as first:
        response = seo_client.get(f"{PAGE}/roadmaps/{WEB}")
    with _count_statements(engine) as second:
        again = seo_client.get(f"{PAGE}/roadmaps/{WEB}")
    assert first and len(second) == 1  # only the sections read, so a switch applies at once
    assert again.text == response.text
    assert response.headers["cache-control"] == "no-cache"
    etag = response.headers["etag"]
    conditional = seo_client.get(f"{PAGE}/roadmaps/{WEB}", headers={"If-None-Match": etag})
    assert conditional.status_code == 304 and conditional.content == b""
    assert conditional.headers["etag"] == etag
    weak = seo_client.get(f"{PAGE}/roadmaps/{WEB}", headers={"If-None-Match": f"W/{etag}"})
    assert weak.status_code == 304
    other = seo_client.get(f"{PAGE}/roadmaps/{WEB}", headers={"If-None-Match": '"nope"'})
    assert other.status_code == 200


def test_an_edit_appears_after_the_cache_time(
    seo_client: TestClient,
    db_session: Session,
    advance_clock: Advance,
) -> None:
    path = db_session.scalars(select(Path).where(Path.slug == WEB)).one()
    before = read_page(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}").text)
    path.title_en = "A brand new title"
    db_session.flush()
    assert read_page(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}").text).title == before.title
    advance_clock(timedelta(seconds=31))
    after = read_page(seo_client.get(f"{PAGE}/en/roadmaps/{WEB}").text)
    assert after.title == "A brand new title · Tadrij"


def test_list_pages_show_at_most_fifty_children(
    seo_client: TestClient, db_session: Session
) -> None:
    for number in range(55):
        _insert_path(db_session, slug=f"bulk-{number:02d}", display_order=100 + number)
    page = read_page(seo_client.get(f"{PAGE}/en/roadmaps").text)
    paths = [href for href in page.hrefs if href.startswith("/en/roadmaps/")]
    assert len(paths) == 50


@pytest.mark.parametrize(
    "address",
    [f"roadmaps/{WEB}", "roadmaps", "trainers/layla-haddad", "live/first-github-repo", "live"],
)
def test_queries_per_page_do_not_grow_with_the_data(
    app_factory: AppFactory,
    shell_file: FilePath,
    db_session: Session,
    engine: Engine,
    address: str,
) -> None:
    def fresh() -> TestClient:  # a new app has an empty cache, so every request renders
        return client_for(app_factory(web_shell_url=str(shell_file)))

    with _count_statements(engine) as few:
        fresh().get(f"{PAGE}/{address}")
    path = db_session.scalars(select(Path).where(Path.slug == WEB)).one()
    for number in range(6):
        _add_topic(db_session, path, f"more-{number}", 100 + number)
        _insert_path(db_session, slug=f"more-path-{number}", display_order=200 + number)
        _new_session(db_session, slug=f"more-session-{number}")
    with _count_statements(engine) as many:
        response = fresh().get(f"{PAGE}/{address}")
    assert response.status_code == 200
    assert len(many) == len(few)
    assert 0 < len(few) <= 4


def test_the_page_route_is_public_and_read_only(seo_client: TestClient) -> None:
    assert seo_client.get(f"{PAGE}/roadmaps").status_code == 200  # signed out
    methods = ("POST", "PUT", "PATCH", "DELETE")
    for method in methods:
        assert seo_client.request(method, f"{PAGE}/roadmaps").status_code == 403  # CSRF first
    with_csrf(seo_client)
    for method in methods:
        assert seo_client.request(method, f"{PAGE}/roadmaps").status_code == 405


@pytest.mark.parametrize(
    "address,lang,draft_prefix",
    [
        ("privacy", "ar", "مسودة: "),
        ("terms", "ar", "مسودة: "),
        ("en/privacy", "en", "Draft: "),
        ("en/terms", "en", "Draft: "),
    ],
)
def test_legal_pages_show_draft_prefix_when_not_reviewed(
    app_factory: AppFactory,
    shell_file: FilePath,
    address: str,
    lang: str,
    draft_prefix: str,
) -> None:
    """Legal pages show a draft prefix when LEGAL_REVIEWED is false."""
    settings = {"web_shell_url": str(shell_file), "public_base_url": "https://tadrij.test"}
    client = client_for(app_factory(**settings))
    response = client.get(f"{PAGE}/{address}")
    assert response.status_code == 200
    page = read_page(response.text)
    assert draft_prefix in page.metas["description"]
    assert page.html_attrs["lang"] == lang


@pytest.mark.parametrize(
    "address,lang",
    [
        ("privacy", "ar"),
        ("terms", "ar"),
        ("en/privacy", "en"),
        ("en/terms", "en"),
    ],
)
def test_legal_pages_drop_draft_prefix_when_reviewed(
    app_factory: AppFactory,
    shell_file: FilePath,
    address: str,
    lang: str,
) -> None:
    """Legal pages drop the draft prefix when LEGAL_REVIEWED is true."""
    settings = {
        "web_shell_url": str(shell_file),
        "public_base_url": "https://tadrij.test",
        "legal_reviewed": True,
    }
    client = client_for(app_factory(**settings))
    response = client.get(f"{PAGE}/{address}")
    assert response.status_code == 200
    page = read_page(response.text)
    description = page.metas["description"]
    # Should not start with draft prefixes
    assert not description.startswith("Draft: ")
    assert not description.startswith("مسودة: ")
    assert page.html_attrs["lang"] == lang


def _pick(db: Session, topic: Topic, title: str, **overrides: Any) -> None:
    """A contribution to `topic` with its own link (an open link is unique per level)."""
    url = "https://example.org/" + str(abs(hash((title, overrides.get("depth", 1)))))
    _contribute(db, topic_id=topic.id, title=title, url=url, **overrides)


def _written_topic(db: Session, path_slug: str = "topic-demo", **topic: Any) -> Topic:
    """A new live path with one topic that has an Essentials and a Practitioner level."""
    path = _insert_path(db, slug=path_slug, title_en="Demo path", title_ar="مسار")
    row = _add_topic(db, path, "arrays", 1, title_en="Arrays", title_ar="المصفوفات", **topic)
    for depth, hours in ((1, 4), (2, 9)):
        level = TopicLevel(
            topic_id=row.id,
            depth=depth,
            summary_ar="ملخص",
            summary_en=f"Summary {depth}",
            hours=hours,
        )
        db.add(level)
        db.flush()
        db.add(LevelOutcome(level_id=level.id, position=1, text_ar="ن", text_en=f"Outcome {depth}"))
        db.add(
            Resource(
                level_id=level.id,
                position=1,
                kind="video",
                title_ar="ف",
                title_en=f"Video {depth}",
                url="https://example.org/v",
            )
        )
    db.flush()
    return row


def test_a_topic_page_lists_every_written_level_with_head_and_breadcrumb(
    seo_client: TestClient, db_session: Session
) -> None:
    _written_topic(db_session)
    response = seo_client.get(f"{PAGE}/en/roadmaps/topic-demo/arrays")
    assert response.status_code == 200
    page = read_page(response.text)
    assert page.title == "Arrays · Demo path · Tadrij"
    assert page.headings == ["Arrays"]
    assert link(page, "canonical") == f"{BASE}/en/roadmaps/topic-demo/arrays"
    assert link(page, "alternate", "ar") == f"{BASE}/roadmaps/topic-demo/arrays"
    assert link(page, "alternate", "en") == f"{BASE}/en/roadmaps/topic-demo/arrays"
    assert link(page, "alternate", "x-default") == f"{BASE}/roadmaps/topic-demo/arrays"
    assert page.metas["og:image"].startswith(f"{BASE}/api/seo/og/topic/topic-demo/arrays.png")
    for text in ("Essentials - 4 hours", "Practitioner - 9 hours", "Summary 1", "Summary 2"):
        assert text in response.text
    assert {"Outcome 1", "Outcome 2", "Video 1 (Video)", "Video 2 (Video)"} <= set(page.list_items)
    names = [c["name"] for c in json_ld_blocks(response.text)[0]["itemListElement"]]
    assert names == ["Home", "Roadmaps", "Demo path", "Arrays"]
    arabic = seo_client.get(f"{PAGE}/roadmaps/topic-demo/arrays")
    assert "الأساسيات - 4 ساعة" in arabic.text
    assert link(read_page(arabic.text), "canonical") == f"{BASE}/roadmaps/topic-demo/arrays"


def test_a_topic_page_shows_only_accepted_visible_contributions_as_plain_text(
    seo_client: TestClient, db_session: Session
) -> None:
    topic = _written_topic(db_session)
    _pick(db_session, topic, title="Accepted gem")
    _pick(db_session, topic, depth=2, title="Deep gem")
    _pick(db_session, topic, title="Hidden gem", hidden_at=clock.now())
    _pick(db_session, topic, title="Waiting gem", status="in_review", decided_at=None)
    _pick(
        db_session,
        topic,
        title="Declined gem",
        status="declined",
        reviewer_note="No",
    )
    _pick(db_session, topic, title=HOSTILE)
    for number in range(6):
        _pick(
            db_session,
            topic,
            depth=3,
            title=f"Mastery pick {number}",
        )
    response = seo_client.get(f"{PAGE}/en/roadmaps/topic-demo/arrays")
    text = response.text
    assert "Accepted gem" in text and "Deep gem" in text
    for refused in ("Hidden gem", "Waiting gem", "Declined gem", "https://example.org/a"):
        assert refused not in text
    assert text.count("Mastery pick") == 5  # at most five per level, newest first
    assert "From the community - Mastery" in text
    assert "<script>alert" not in text and "&lt;/script&gt;" in text
    assert len(json_ld_blocks(text)) == 1


@pytest.mark.parametrize("prefix", ["", "en/"])
def test_a_topic_page_is_404_when_there_is_nothing_public_to_show(
    seo_client: TestClient, db_session: Session, prefix: str
) -> None:
    path = _insert_path(db_session, slug="topic-edge")
    _add_topic(db_session, path, "a-fork", 1, kind="fork")
    _add_topic(db_session, path, "a-milestone", 2, kind="milestone")
    _insert_path(db_session, slug="topic-soon", status="coming_soon")
    for address in (
        "roadmaps/topic-edge/a-fork",
        "roadmaps/topic-edge/a-milestone",
        "roadmaps/topic-edge/no-such-topic",
        "roadmaps/topic-edge/contributions",
        "roadmaps/no-such-path/arrays",
        "roadmaps/topic-edge/Bad_Slug",
        "roadmaps/topic-edge/arrays/extra",
    ):
        response = seo_client.get(f"{PAGE}/{prefix}{address}")
        assert response.status_code == 404, address
        assert response.headers["x-robots-tag"] == "noindex"


def test_a_topic_of_a_draft_path_is_410_and_never_leaks(
    seo_client: TestClient, db_session: Session
) -> None:
    path = _insert_path(db_session, slug="topic-draft", status="draft", title_en="Secret plan")
    _add_topic(db_session, path, "arrays", 1, title_en="Secret topic")
    response = seo_client.get(f"{PAGE}/en/roadmaps/topic-draft/arrays")
    assert response.status_code == 410
    assert response.headers["x-robots-tag"] == "noindex"
    assert "Secret" not in response.text
    assert seo_client.get(f"{PAGE}/en/roadmaps/topic-draft?topic=arrays").status_code == 410


def test_hostile_topic_titles_are_escaped_on_the_topic_page(
    seo_client: TestClient, db_session: Session
) -> None:
    path = _insert_path(db_session, slug="topic-hostile", title_en=HOSTILE, title_ar=HOSTILE)
    _add_topic(db_session, path, "bad-topic", 1, title_en=HOSTILE, title_ar=HOSTILE)
    for address in (
        "en/roadmaps/topic-hostile/bad-topic",
        "en/roadmaps/topic-hostile?topic=bad-topic",
    ):
        text = seo_client.get(f"{PAGE}/{address}").text
        assert "<script>alert" not in text and "</title></script" not in text
        assert "<!--" not in text.replace("<!--tadrij", "")
        blocks = json_ld_blocks(text)
        page = read_page(text)
        assert page.script_count == 1 + len(blocks) and len(page.headings) == 1
        assert blocks[0]["itemListElement"][-1]["name"] == HOSTILE


def test_a_topic_page_costs_the_same_queries_whatever_the_amount_of_content(
    app_factory: AppFactory, shell_file: FilePath, db_session: Session, engine: Engine
) -> None:
    topic = _written_topic(db_session)

    def fresh() -> TestClient:
        return client_for(app_factory(web_shell_url=str(shell_file)))

    with _count_statements(engine) as few:
        fresh().get(f"{PAGE}/roadmaps/topic-demo/arrays")
    for number in range(8):
        _pick(
            db_session,
            topic,
            title=f"Pick {number}",
        )
    path = db_session.scalars(select(Path).where(Path.slug == "topic-demo")).one()
    for number in range(6):
        _add_topic(db_session, path, f"extra-{number}", 5 + number)
    with _count_statements(engine) as many:
        fresh().get(f"{PAGE}/roadmaps/topic-demo/arrays")
    assert len(many) == len(few) <= 7


def test_a_generated_topic_slug_never_is_the_reserved_contributions_word() -> None:
    reserved = frozenset({RESERVED_TOPIC_SLUG})
    assert slugify("Contributions", set(), "topic", reserved) == "contributions-2"
    assert slugify("Arrays", set(), "topic", reserved) == "arrays"
