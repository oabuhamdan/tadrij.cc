"""The head of a page: one `PageMeta` that the head builder turns into tags.

Title, description, canonical, alternates, Open Graph, X cards, JSON-LD and the verification
tags all come from here; the frontend's `usePageMeta` keeps the elements marked `data-seo` in
step after client-side navigation.
"""

from dataclasses import dataclass
from typing import Any

from app.core.settings import Settings
from app.seo.brand import LANGUAGES, Brand, Lang
from app.seo.escape import escape, json_ld
from app.seo.og_style import CARD_HEIGHT, CARD_WIDTH
from app.seo.structured_data import absolute_url

MAX_TITLE = 70
MAX_DESCRIPTION = 160
ELLIPSIS = "…"
TITLE_SEPARATOR = " · "
LOCALES: dict[Lang, str] = {"ar": "ar_AR", "en": "en_US"}


@dataclass(frozen=True)
class PageMeta:
    """What the head says about a page. `path` is language-neutral; `None` means no canonical
    (error pages)."""

    lang: Lang
    title: str  # final, with the brand
    description: str
    path: str | None
    query: str = ""
    noindex: bool = False
    nofollow: bool = False  # with `noindex`: the page is for people holding the link only
    og_type: str = "website"
    og_image_path: str = "/api/seo/og/site.png"
    og_image_alt: str = ""
    verification: bool = False  # home pages only
    json_ld: tuple[dict[str, Any], ...] = ()


def cut_at_word(text: str, limit: int) -> str:
    """`text` with spaces collapsed, cut at a word boundary to at most `limit` characters
    (an ellipsis marks a cut)."""
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    room = limit - len(ELLIPSIS)
    cut = clean[:room]
    space = cut.rfind(" ")
    if clean[room] != " " and space > 0:
        cut = cut[:space]
    return cut.rstrip(" ,;:.-،؛") + ELLIPSIS


def title_with_brand(page_title: str, brand_name: str) -> str:
    """`<page title> · <brand>` within 70 characters; the page title is shortened first."""
    suffix = TITLE_SEPARATOR + brand_name
    return cut_at_word(page_title, MAX_TITLE - len(suffix)) + suffix


def _tag(name: str, content: str, attribute: str = "name", seo: str = "") -> str:
    marker = f' data-seo="{seo}"' if seo else ""
    return f'<meta {attribute}="{name}" content="{escape(content)}"{marker}>'


def render_head(meta: PageMeta, settings: Settings, brand: Brand) -> str:
    """The tags that replace the shell's head marker, every value escaped for its context."""
    base = settings.public_base_url
    lines = [
        f'<title data-seo="title">{escape(meta.title)}</title>',
        _tag("description", meta.description, seo="description"),
    ]
    if meta.noindex:
        directive = "noindex, nofollow" if meta.nofollow else "noindex"
        lines.append(_tag("robots", directive, seo="robots"))
    if meta.path is not None:
        lines += _canonical_and_alternates(meta, meta.path, base)
        lines += _social_tags(meta, meta.path, base, brand)
    if meta.verification:
        lines += _verification_tags(settings)
    lines += [
        '<link rel="icon" href="/favicon.ico" sizes="48x48">',
        '<link rel="icon" href="/favicon-32x32.png" sizes="32x32" type="image/png">',
        '<link rel="icon" href="/favicon-16x16.png" sizes="16x16" type="image/png">',
        '<link rel="manifest" href="/manifest.webmanifest">',
    ]
    lines += [json_ld(block) for block in meta.json_ld]
    return "\n".join(lines)


def _alternate(hreflang: str, href: str, seo: str) -> str:
    return (
        f'<link rel="alternate" hreflang="{hreflang}" href="{escape(href)}" '
        f'data-seo="alternate-{seo}">'
    )


def _canonical_and_alternates(meta: PageMeta, path: str, base: str) -> list[str]:
    own = absolute_url(base, meta.lang, path + meta.query)
    lines = [f'<link rel="canonical" href="{escape(own)}" data-seo="canonical">']
    for lang in LANGUAGES:
        href = absolute_url(base, lang, path + meta.query)
        lines.append(_alternate(lang, href, lang))
    default = absolute_url(base, "ar", path + meta.query)
    lines.append(_alternate("x-default", default, "default"))
    return lines


def _social_tags(meta: PageMeta, path: str, base: str, brand: Brand) -> list[str]:
    lang = meta.lang
    other: Lang = "en" if lang == "ar" else "ar"
    image = f"{base}{meta.og_image_path}?lang={lang}"
    url = absolute_url(base, lang, path + meta.query)
    alt = meta.og_image_alt or meta.title
    return [
        _tag("og:type", meta.og_type, "property"),
        _tag("og:site_name", brand.name(lang), "property"),
        _tag("og:title", meta.title, "property"),
        _tag("og:description", meta.description, "property"),
        _tag("og:url", url, "property"),
        _tag("og:image", image, "property"),
        _tag("og:image:width", str(CARD_WIDTH), "property"),
        _tag("og:image:height", str(CARD_HEIGHT), "property"),
        _tag("og:image:alt", alt, "property"),
        _tag("og:locale", LOCALES[lang], "property"),
        _tag("og:locale:alternate", LOCALES[other], "property"),
        _tag("twitter:card", "summary_large_image"),
        _tag("twitter:title", meta.title),
        _tag("twitter:description", meta.description),
        _tag("twitter:image", image),
        _tag("twitter:image:alt", alt),
    ]


def _verification_tags(settings: Settings) -> list[str]:
    tags = []
    if settings.google_site_verification:
        tags.append(_tag("google-site-verification", settings.google_site_verification))
    if settings.bing_site_verification:
        tags.append(_tag("msvalidate.01", settings.bing_site_verification))
    return tags
