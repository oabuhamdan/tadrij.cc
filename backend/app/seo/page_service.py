"""Decide a page: its route, status and content, then pour it into the shell.

`render_page` is the one entry point; it reads the database only through `content`, which
returns public rows only, so a draft or unpublished item never reaches the HTML.
"""

import hashlib
from dataclasses import dataclass, replace

from sqlalchemy.orm import Session

from app.core.settings import Settings
from app.seo.body import render_body, render_error_body
from app.seo.brand import Brand, Lang, brand_of
from app.seo.content import PageContent, load_content
from app.seo.meta import PageMeta, cut_at_word, render_head, title_with_brand
from app.seo.routes import Route, language_of, parse_address, section_of
from app.seo.shell import fill_shell
from app.seo.structured_data import build_json_ld
from app.seo.words import WORDS
from app.site_sections.keys import SectionKey

MAX_DESCRIPTION = 160
NOINDEX_NOFOLLOW = "noindex, nofollow"


@dataclass(frozen=True)
class RenderedPage:
    """A finished page: status, the full HTML and its `ETag`."""

    status: int
    html: str
    etag: str
    robots: str = ""  # the `X-Robots-Tag` of a 200 page that must not be indexed


def _etag(html: str) -> str:
    return '"' + hashlib.sha256(html.encode()).hexdigest()[:32] + '"'


def _preview_path(route: Route, content: PageContent) -> str:
    """The share preview of a page: its own for a path, topic and trainer, else the site's."""
    if route.kind == "topic":
        return f"/api/seo/og/topic/{route.slug}/{route.child}.png"
    if route.kind == "card":
        return f"/api/seo/og/progress/{route.slug}.png"
    if route.kind in ("path", "trainer"):
        return f"/api/seo/og/{route.kind}/{route.slug}.png"
    return "/api/seo/og/site.png"


def _meta_for(route: Route, content: PageContent, settings: Settings, brand: Brand) -> PageMeta:
    words = WORDS[route.lang]
    is_home = route.kind == "static" and not route.name
    return PageMeta(
        lang=route.lang,
        title=title_with_brand(content.title, brand.name(route.lang)),
        description=cut_at_word(content.summary or brand.tagline(route.lang), MAX_DESCRIPTION),
        path=route.path,
        og_image_path=_preview_path(route, content),
        verification=is_home,
        noindex=route.kind == "card",
        nofollow=route.kind == "card",
        json_ld=tuple(build_json_ld(settings.public_base_url, brand, route, content, words.home)),
    )


def _error_page(status: int, lang: Lang, settings: Settings, shell: str) -> RenderedPage:
    """A 404 or 410 page: the same shell, `noindex`, a generic title, no canonical."""
    brand, words = brand_of(settings), WORDS[lang]
    title, text = (
        (words.gone_title, words.gone_text)
        if status == 410
        else (words.not_found_title, words.not_found_text)
    )
    meta = PageMeta(
        lang=lang,
        title=title_with_brand(title, brand.name(lang)),
        description=text,
        path=None,
        noindex=True,
    )
    html = fill_shell(
        shell, lang, render_head(meta, settings, brand), render_error_body(lang, status)
    )
    return RenderedPage(status, html, _etag(html))


def render_page(
    session: Session,
    settings: Settings,
    address: str,
    topic: str | None,
    shell: str,
    hidden: frozenset[SectionKey] = frozenset(),
) -> RenderedPage:
    """The page at `address` (no leading slash; `en/` prefix for English) as full HTML.

    200 for a public page; 404 for an unknown or malformed address, an unknown slug, a coming
    soon path or a `topic` the path does not have; 410 for a draft path or an unpublished
    course (it exists but is not public). A page of a `hidden` section is the same 404 before
    its content is read (ADR 0015).
    """
    route = parse_address(address)
    if route is None:
        return _error_page(404, language_of(address), settings, shell)
    if section_of(route) in hidden:
        return _error_page(404, route.lang, settings, shell)
    if route.kind == "path" and topic is not None:
        route = replace(route, kind="topic", child=topic)  # `?topic=` is the topic page's content
    brand = brand_of(settings)
    content = load_content(session, route, topic, brand, settings)
    if isinstance(content, int):
        return _error_page(content, route.lang, settings, shell)
    meta = _meta_for(route, content, settings, brand)
    html = fill_shell(
        shell, route.lang, render_head(meta, settings, brand), render_body(route.lang, content)
    )
    robots = NOINDEX_NOFOLLOW if route.kind == "card" else ""
    return RenderedPage(200, html, _etag(html), robots)
