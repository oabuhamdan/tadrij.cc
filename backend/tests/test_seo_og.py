"""Share-preview images and PNG icons (spec feature `share-previews`, ADR 0011)."""

import re
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path as FilePath

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session

from app.core import clock
from app.core.models import RateLimitCounter
from app.seo import og_image, og_style
from app.seo.brand import Brand
from app.seo.og_image import Card, PreviewCache
from tests.conftest import AppFactory, client_for
from tests.seo_support import read_page
from tests.test_courses import _count_statements
from tests.test_roadmaps import _insert_path
from tests.test_seo_page import PAGE, WEB, _add_topic, _topics

pytest_plugins = ["tests.seo_fixtures"]  # fixtures: seo_client, shell_file, advance_clock

OG = "/api/seo/og"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BRAND = Brand("تدريج", "Tadrij", "ت", "T", "م")
ARABIC_AND_LATIN = "تعلّم Python و SQL خطوة بخطوة مع React وDjango"


@pytest.fixture(autouse=True)
def fresh_og_counters(engine: Engine) -> Iterator[None]:
    """The `og` rate-limit counters commit for real; start and end each test without them."""
    for turn in ("before", "after"):
        with engine.begin() as connection:
            connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket == "og"))
        if turn == "before":
            yield


def _decode(content: bytes) -> Image.Image:
    image = Image.open(BytesIO(content))
    image.load()
    return image


def _first_topic(db: Session) -> str:
    return _topics(db)[0].slug


@pytest.mark.parametrize("lang", ["ar", "en"])
def test_each_preview_is_a_1200_by_630_png(
    seo_client: TestClient, db_session: Session, lang: str
) -> None:
    topic = _first_topic(db_session)
    for url in (
        f"{OG}/site.png",
        f"{OG}/path/{WEB}.png",
        f"{OG}/topic/{WEB}/{topic}.png",
        f"{OG}/trainer/layla-haddad.png",
    ):
        response = seo_client.get(url, params={"lang": lang})
        assert response.status_code == 200, url
        assert response.headers["content-type"] == "image/png"
        assert _decode(response.content).size == (1200, 630)


def test_arabic_is_the_default_language_and_other_languages_are_422(
    seo_client: TestClient,
) -> None:
    default = seo_client.get(f"{OG}/path/{WEB}.png").content
    assert default == seo_client.get(f"{OG}/path/{WEB}.png?lang=ar").content
    assert default != seo_client.get(f"{OG}/path/{WEB}.png?lang=en").content
    assert seo_client.get(f"{OG}/site.png?lang=fr").status_code == 422


def test_pages_without_a_public_preview_are_404_json(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="hidden-draft", status="draft")
    _insert_path(db_session, slug="soon-path", status="coming_soon")
    topic = _first_topic(db_session)
    for url in (
        f"{OG}/path/nope.png",
        f"{OG}/path/Bad_Slug.png",
        f"{OG}/path/hidden-draft.png",
        f"{OG}/path/soon-path.png",
        f"{OG}/topic/{WEB}/nope.png",
        f"{OG}/topic/hidden-draft/{topic}.png",
        f"{OG}/trainer/nobody.png",
    ):
        response = seo_client.get(url)
        assert response.status_code == 404, url
        assert response.json()["code"] == "not_found"


def test_a_different_title_draws_different_bytes(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="one", title_en="First title")
    _insert_path(db_session, slug="two", title_en="Second title")
    one = seo_client.get(f"{OG}/path/one.png?lang=en").content
    assert one != seo_client.get(f"{OG}/path/two.png?lang=en").content


def test_long_and_mixed_script_titles_render(seo_client: TestClient, db_session: Session) -> None:
    _insert_path(db_session, slug="long", title_en="word " * 24, title_ar=ARABIC_AND_LATIN * 2)
    for lang in ("ar", "en"):
        response = seo_client.get(f"{OG}/path/long.png", params={"lang": lang})
        assert response.status_code == 200
        assert _decode(response.content).size == (1200, 630)


def _ink_box(image: Image.Image, colour: str, top: int = 0) -> tuple[int, int, int, int] | None:
    """Bounding box of the pixels that are exactly `colour`, from row `top` down."""
    target = tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))
    rgb = image.convert("RGB")
    pixels = rgb.load()
    assert pixels is not None
    hits = [
        (x, y) for y in range(top, rgb.height) for x in range(rgb.width) if pixels[x, y] == target
    ]
    if not hits:
        return None
    xs, ys = [x for x, _ in hits], [y for _, y in hits]
    return min(xs), min(ys), max(xs), max(ys)


def test_a_200_character_title_wraps_to_three_lines_above_the_subline() -> None:
    card = Card("كلمة " * 40, "subline")
    image = _decode(og_image.render_card(card, "ar", BRAND, FONT))
    box = _ink_box(image, og_style.INK, top=og_style.TITLE_TOP - 5)
    assert box is not None
    assert box[3] < og_style.SUBLINE_TOP  # three lines at most, none runs into the subline
    english = _decode(og_image.render_card(Card("word " * 40), "en", BRAND, FONT))
    assert _ink_box(english, og_style.INK, top=og_style.SUBLINE_TOP) is None


def test_arabic_text_starts_at_the_right_and_english_at_the_left() -> None:
    arabic = _decode(og_image.render_card(Card("مسار البيانات"), "ar", BRAND, FONT))
    english = _decode(og_image.render_card(Card("Data path"), "en", BRAND, FONT))
    ar_box = _ink_box(arabic, og_style.INK, top=og_style.TITLE_TOP - 5)
    en_box = _ink_box(english, og_style.INK, top=og_style.TITLE_TOP - 5)
    assert ar_box is not None and en_box is not None
    assert ar_box[0] > 600 and ar_box[2] > 1100
    assert en_box[0] < 100 and en_box[2] < 600


def test_headers_etag_and_the_304(seo_client: TestClient) -> None:
    response = seo_client.get(f"{OG}/path/{WEB}.png")
    assert response.headers["cache-control"] == "public, max-age=3600"
    etag = response.headers["etag"]
    again = seo_client.get(f"{OG}/path/{WEB}.png", headers={"If-None-Match": etag})
    assert again.status_code == 304
    assert again.content == b""
    assert seo_client.get(f"{OG}/path/{WEB}.png?lang=en").headers["etag"] != etag


def test_the_image_changes_when_the_source_does(
    seo_client: TestClient, db_session: Session
) -> None:
    path = _insert_path(db_session, slug="edited", title_en="Before")
    first = seo_client.get(f"{OG}/path/edited.png?lang=en")
    path.title_en = "After"
    path.updated_at = clock.now().replace(year=clock.now().year + 1)
    db_session.flush()
    second = seo_client.get(f"{OG}/path/edited.png?lang=en")
    assert second.headers["etag"] != first.headers["etag"]
    assert second.content != first.content


def test_a_repeat_request_is_answered_from_the_cache(
    seo_client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="cached", title_en="Cached once")
    before = og_image.stats()
    first = seo_client.get(f"{OG}/path/cached.png?lang=en")
    after_first = og_image.stats()
    second = seo_client.get(f"{OG}/path/cached.png?lang=en")
    after_second = og_image.stats()
    assert first.content == second.content
    assert after_first.renders == before.renders + 1
    assert after_second.renders == after_first.renders
    assert after_second.cache_hits == after_first.cache_hits + 1


def test_the_cache_keeps_the_128_most_recent_images() -> None:
    cache = PreviewCache()
    for number in range(129):
        cache.get_or_render(number, lambda: b"image")
    cache.get_or_render(1, lambda: b"drawn again")  # still cached: only 0 was dropped
    cache.get_or_render(0, lambda: b"drawn again")
    assert cache.stats().renders == 130
    assert cache.stats().cache_hits == 1


def test_a_request_waiting_for_a_slot_gets_503_busy(
    seo_client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    _insert_path(db_session, slug="waits", title_en="Waits for a slot")
    monkeypatch.setattr(og_image, "BUSY_WAIT_SECONDS", 0.05)
    taken = og_image.PREVIEWS.hold_slots()
    try:
        response = seo_client.get(f"{OG}/path/waits.png?lang=en")
    finally:
        og_image.PREVIEWS.release_slots(taken)
    assert response.status_code == 503
    assert response.json()["code"] == "busy"
    # the page was read and released before the wait, so the same path recovers afterwards
    assert seo_client.get(f"{OG}/path/waits.png?lang=en").status_code == 200


def test_previews_are_rate_limited_per_client(app_factory: AppFactory) -> None:
    client = client_for(app_factory(), ("198.51.100.77", 50000))
    etag = client.get(f"{OG}/site.png").headers["etag"]
    codes = [
        client.get(f"{OG}/site.png", headers={"If-None-Match": etag}).status_code
        for _ in range(120)
    ]
    assert codes[:119] == [304] * 119
    assert codes[119] == 429
    assert client.get(f"{OG}/site.png").json()["code"] == "rate_limited"


def test_the_preview_costs_the_same_queries_for_few_and_many_topics(
    seo_client: TestClient, db_session: Session, engine: Engine
) -> None:
    path = _insert_path(db_session, slug="counted", title_en="Counted")
    _add_topic(db_session, path, "t-one", 1, title_en="One")
    with _count_statements(engine) as few:
        assert seo_client.get(f"{OG}/topic/counted/t-one.png?lang=en").status_code == 200
    for step in range(2, 12):
        _add_topic(db_session, path, f"t-{step}", step)
    with _count_statements(engine) as many:
        assert seo_client.get(f"{OG}/topic/counted/t-one.png?lang=en").status_code == 200
    assert len(few) == len(many)


def test_the_colours_equal_the_design_tokens() -> None:
    tokens = (FilePath(__file__).parents[2] / "frontend/src/design-system/tokens.css").read_text()

    def token(name: str) -> str:
        found = re.search(rf"--color-{name}:\s*(#[0-9A-Fa-f]{{6}})", tokens)
        assert found is not None, name
        return found.group(1).upper()

    assert token("brand") == og_style.BRAND
    assert token("ink") == og_style.INK
    assert token("ground") == og_style.GROUND
    assert token("surface") == og_style.SURFACE
    assert token("text-muted") == og_style.TEXT_MUTED
    assert token("amber") == og_style.AMBER


@pytest.mark.parametrize(
    ("name", "size"), [("apple-touch-icon", 180), ("icon-192", 192), ("icon-512", 512)]
)
def test_icons_are_square_pngs_of_their_size(seo_client: TestClient, name: str, size: int) -> None:
    response = seo_client.get(f"/api/seo/icons/{name}.png")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.headers["cache-control"] == "public, max-age=86400"
    assert _decode(response.content).size == (size, size)


def test_an_unknown_icon_is_404(seo_client: TestClient) -> None:
    response = seo_client.get("/api/seo/icons/icon-1024.png")
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_pages_point_og_image_at_their_preview(seo_client: TestClient, db_session: Session) -> None:
    topic = _first_topic(db_session)
    cases = {
        "": "/api/seo/og/site.png?lang=ar",
        "roadmaps": "/api/seo/og/site.png?lang=ar",
        f"roadmaps/{WEB}": f"/api/seo/og/path/{WEB}.png?lang=ar",
        "trainers/layla-haddad": "/api/seo/og/trainer/layla-haddad.png?lang=ar",
        f"en/roadmaps/{WEB}": f"/api/seo/og/path/{WEB}.png?lang=en",
    }
    for address, image in cases.items():
        metas = read_page(seo_client.get(f"{PAGE}/{address}").text).metas
        assert metas["og:image"] == f"https://tadrij.test{image}", address
        assert metas["twitter:image"] == metas["og:image"]
        assert (metas["og:image:width"], metas["og:image:height"]) == ("1200", "630")
        assert metas["og:image:alt"] and metas["twitter:image:alt"]
    topic_page = seo_client.get(f"{PAGE}/roadmaps/{WEB}", params={"topic": topic}).text
    expected = f"https://tadrij.test/api/seo/og/topic/{WEB}/{topic}.png?lang=ar"
    assert read_page(topic_page).metas["og:image"] == expected
