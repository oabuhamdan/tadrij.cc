"""HTTP for the generated images: share previews (`/og/...`) and PNG icons (`/icons/...`).

`register` adds them to `router.py`'s router (one plain router per feature), so they share its
`/api/seo` prefix, tag and `public` policy. All public, read only, drawn locally.
Previews are rate limited per client (bucket `og`, 120 a minute), cached in process and answer
304 to a matching `If-None-Match` without drawing; 404 `not_found` for a page without a
preview, 503 `busy` when both render slots stay taken for 5 s.
"""

import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.rate_limit import rate_limit
from app.core.settings import Settings
from app.seo import og_content, og_image, og_style
from app.seo.brand import Lang, brand_of
from app.seo.etag import matches
from app.seo.og_content import Preview
from app.seo.og_image import Busy

PREVIEW_CACHE_CONTROL = "public, max-age=3600"
CARD_CACHE_CONTROL = "no-store"  # a progress card image must vanish the moment sharing stops
ICON_CACHE_CONTROL = "public, max-age=86400"
OG_LIMIT_PER_MINUTE = 120
PNG = "image/png"
limited = Depends(rate_limit("og", OG_LIMIT_PER_MINUTE))


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


LangQuery = Annotated[Lang, Query()]
SettingsDep = Annotated[Settings, Depends(_settings)]


def _not_found() -> ApiError:
    return ApiError(404, "not_found", "There is no preview for this page.")


def _answer(
    request: Request,
    settings: Settings,
    lang: Lang,
    preview: Preview | None,
    session: Session | None = None,
    cache_control: str = PREVIEW_CACHE_CONTROL,
) -> Response:
    """The PNG for `preview` (304 when the client already has it).

    The page is already read, so the session's connection goes back to the pool before the
    request may wait for a render slot.
    """
    if session is not None:
        session.commit()
    if preview is None:
        raise _not_found()
    brand = brand_of(settings)
    key = (*preview.key, brand.name(lang), brand.mark, settings.og_font_path)
    etag = '"' + hashlib.sha256("\x1f".join(key).encode()).hexdigest()[:32] + '"'
    headers = {"Cache-Control": cache_control, "ETag": etag}
    if matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers=headers)
    try:
        image = og_image.PREVIEWS.get_or_render(
            key,
            lambda: og_image.render_card(preview.card, lang, brand, settings.og_font_path),
        )
    except Busy:
        raise ApiError(
            503, "busy", "Previews are busy. Try again shortly.", headers={"Retry-After": "5"}
        ) from None
    return Response(image, media_type=PNG, headers=headers)


def site_image(request: Request, settings: SettingsDep, lang: LangQuery = "ar") -> Response:
    """The default preview: brand and tagline (home, list pages and any page without its own)."""
    return _answer(request, settings, lang, og_content.site_preview(brand_of(settings), lang))


def path_image(
    slug: str, request: Request, session: SessionDep, settings: SettingsDep, lang: LangQuery = "ar"
) -> Response:
    """The preview of a live path; a draft, coming-soon or unknown path has none (404)."""
    return _answer(request, settings, lang, og_content.path_preview(session, slug, lang), session)


def topic_image(
    path_slug: str,
    topic_slug: str,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    lang: LangQuery = "ar",
) -> Response:
    """The preview of one topic of a live path (404 when either is not public)."""
    preview = og_content.topic_preview(session, path_slug, topic_slug, lang)
    return _answer(request, settings, lang, preview, session)


def trainer_image(
    slug: str, request: Request, session: SessionDep, settings: SettingsDep, lang: LangQuery = "ar"
) -> Response:
    """The preview of a trainer's public profile."""
    return _answer(
        request, settings, lang, og_content.trainer_preview(session, slug, lang), session
    )


def progress_image(
    token: str, request: Request, session: SessionDep, settings: SettingsDep, lang: LangQuery = "ar"
) -> Response:
    """The preview of a shared progress card; an unknown or revoked token has none (404) and
    the image is never cached."""
    preview = og_content.progress_preview(session, token, lang)
    return _answer(request, settings, lang, preview, session, CARD_CACHE_CONTROL)


def icon_image(name: str, settings: SettingsDep) -> Response:
    """The brand mark as a square PNG: `apple-touch-icon` (180), `icon-192` or `icon-512`."""
    size = og_style.ICON_SIZES.get(name)
    if size is None:
        raise _not_found()
    brand = brand_of(settings)
    key = ("icon", name, brand.mark, settings.og_font_path)
    try:
        image = og_image.PREVIEWS.get_or_render(
            key, lambda: og_image.render_icon(size, brand, settings.og_font_path)
        )
    except Busy:
        raise ApiError(503, "busy", "Icons are busy. Try again shortly.") from None
    return Response(image, media_type=PNG, headers={"Cache-Control": ICON_CACHE_CONTROL})


def register(router: APIRouter) -> None:
    """Add the preview and icon routes to the feature's `router` (all public, previews limited)."""
    for path, endpoint in (
        ("/og/site.png", site_image),
        ("/og/path/{slug}.png", path_image),
        ("/og/topic/{path_slug}/{topic_slug}.png", topic_image),
        ("/og/trainer/{slug}.png", trainer_image),
        ("/og/progress/{token}.png", progress_image),
    ):
        router.add_api_route(
            path, endpoint, methods=["GET"], response_class=Response, dependencies=[limited]
        )
    router.add_api_route("/icons/{name}.png", icon_image, methods=["GET"], response_class=Response)
