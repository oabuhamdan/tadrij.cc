"""schema.org structured data (JSON-LD) of a page, built as dicts and serialised by `escape`."""

from typing import Any

from app.seo.brand import Brand, Lang
from app.seo.content import Item, PageContent
from app.seo.routes import Route, public_path

CONTEXT = "https://schema.org"


def absolute_url(base: str, lang: Lang, path: str) -> str:
    """The full address of a site path (maybe with a query) under `base` in `lang`."""
    bare, separator, query = path.partition("?")
    return f"{base}{public_path(lang, bare)}{separator}{query}"


def _organization(base: str, brand: Brand, lang: Lang) -> dict[str, Any]:
    return {
        "@type": "Organization",
        "name": brand.name(lang),
        "url": absolute_url(base, lang, "/"),
        "logo": f"{base}/favicon.svg",
    }


def _breadcrumbs(base: str, lang: Lang, crumbs: tuple[Item, ...], home: str) -> dict[str, Any]:
    items = [Item("/", home), *crumbs]
    return {
        "@context": CONTEXT,
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": position,
                "name": item.title,
                "item": absolute_url(base, lang, item.path),
            }
            for position, item in enumerate(items, start=1)
        ],
    }


def build_json_ld(
    base: str, brand: Brand, route: Route, content: PageContent, home_label: str
) -> list[dict[str, Any]]:
    """The blocks of a page: home gets `WebSite` and `Organization`; every detail page a
    `BreadcrumbList`; a course a `Course`; a trainer a `Person`."""
    lang = route.lang
    if route.kind == "card":
        return []  # a private-by-link page: no structured data, never indexed
    if route.kind == "static":
        if route.name:
            return []
        return [
            {
                "@context": CONTEXT,
                "@type": "WebSite",
                "name": brand.name(lang),
                "url": absolute_url(base, lang, "/"),
                "inLanguage": lang,
            },
            {"@context": CONTEXT, **_organization(base, brand, lang)},
        ]
    blocks = [_breadcrumbs(base, lang, content.crumbs, home_label)]
    page_url = absolute_url(base, lang, route.path)
    if route.kind == "course":
        blocks.append(
            {
                "@context": CONTEXT,
                "@type": "Course",
                "name": content.heading,
                "description": content.summary,
                "url": page_url,
                "provider": _organization(base, brand, lang),
            }
        )
    if route.kind == "trainer":
        blocks.append(
            {
                "@context": CONTEXT,
                "@type": "Person",
                "name": content.heading,
                "jobTitle": content.job_title,
                "url": page_url,
            }
        )
    return blocks
