"""HTTP for search visibility: `/api/seo/page/...`, `sitemap.xml`, `robots.txt`, icons.

All public and read only. The web server maps the public site addresses onto these (see
`frontend/nginx/nginx.conf.template`), so crawlers get real HTML at the real address.
"""

import threading
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.core import clock
from app.core.access import public
from app.core.db import SessionDep
from app.core.settings import Settings
from app.seo import icons, og_router, page_service, robots, sitemap
from app.seo.brand import brand_of
from app.seo.cache import TtlCache
from app.seo.etag import matches
from app.seo.page_service import RenderedPage
from app.seo.routes import is_card_address, is_slug
from app.seo.shell import ShellProvider
from app.site_sections import service as sections

router = APIRouter(prefix="/seo", tags=["seo"], dependencies=[Depends(public)])

PAGE_TTL = timedelta(seconds=30)
MAX_CACHED_PAGES = 1000
NO_CACHE = "no-cache"
NO_STORE = "no-store"  # progress card pages: never kept by any cache
ONE_DAY = "public, max-age=86400"


class SeoState:
    """What one app keeps between requests: the rendered pages and the shell, 30 s each."""

    def __init__(self) -> None:
        self.pages: TtlCache[RenderedPage] = TtlCache(PAGE_TTL, MAX_CACHED_PAGES)
        self.shell = ShellProvider()


_creation = threading.Lock()


def _state(request: Request) -> SeoState:
    with _creation:
        state: SeoState | None = getattr(request.app.state, "seo", None)
        if state is None:
            state = SeoState()
            request.app.state.seo = state
        return state


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(_settings)]
StateDep = Annotated[SeoState, Depends(_state)]


@router.get("/page/{address:path}", response_class=Response, include_in_schema=True)
def page(
    address: str,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    state: StateDep,
    topic: Annotated[str | None, Query()] = None,
) -> Response:
    """A public page as full HTML: the app shell filled with the page's head and summary.

    `address` is the URL path without the leading slash (`en/roadmaps/web-development`); a
    `topic` that is not a well-formed slug is ignored. Answers 200, 404 or 410 as documented in
    the feature README, 304 for a matching `If-None-Match`, 503 when the shell is unavailable.
    """
    wanted = topic if topic is not None and is_slug(topic) else None
    volatile = is_card_address(address)
    hidden = sections.hidden_sections(session)  # in the key, so a switch applies at once
    key = (address, wanted, hidden)
    now = clock.now()
    rendered = None if volatile else state.pages.get(key, now)
    if rendered is None:
        shell = state.shell.get(settings)
        rendered = page_service.render_page(session, settings, address, wanted, shell, hidden)
        if not volatile:
            state.pages.put(key, rendered, now)
    headers = {"Cache-Control": NO_STORE if volatile else NO_CACHE, "ETag": rendered.etag}
    if rendered.status != 200:
        headers["X-Robots-Tag"] = "noindex"
    elif rendered.robots:
        headers["X-Robots-Tag"] = rendered.robots
    if volatile:
        del headers["ETag"]  # a card page is never revalidated: revoking must show at once
    elif rendered.status == 200 and matches(request.headers.get("if-none-match"), rendered.etag):
        return Response(status_code=304, headers=headers)
    return Response(
        rendered.html,
        status_code=rendered.status,
        media_type="text/html",
        headers=headers,
    )


@router.get("/sitemap.xml", response_class=Response)
def sitemap_xml(session: SessionDep, settings: SettingsDep) -> Response:
    """Every public address in Arabic and English with hreflang alternates."""
    return Response(
        sitemap.build_sitemap(session, settings),
        media_type="application/xml",
        headers={"Cache-Control": "public, max-age=300"},
    )


@router.get("/robots.txt", response_class=Response)
def robots_txt(settings: SettingsDep) -> Response:
    """What crawlers may not visit, and where the sitemap is."""
    return Response(
        robots.build_robots(settings),
        media_type="text/plain",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/favicon.svg", response_class=Response)
def favicon(settings: SettingsDep) -> Response:
    """The brand mark as an SVG tile."""
    return Response(
        icons.build_favicon(brand_of(settings)),
        media_type="image/svg+xml",
        headers={"Cache-Control": ONE_DAY},
    )


@router.get("/manifest.webmanifest", response_class=Response)
def manifest(settings: SettingsDep) -> Response:
    """The web app manifest."""
    return Response(
        icons.build_manifest(brand_of(settings)),
        media_type="application/manifest+json",
        headers={"Cache-Control": ONE_DAY},
    )


og_router.register(router)  # the generated images (og_router.py)
