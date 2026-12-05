"""`sitemap.xml`: every public address in both languages, from five fixed queries.

Only public rows: live paths, every trainer, published courses, sessions of public paths.
Topic pages (kind `topic` only) of live paths come last, so the cap trims them first. Never
drafts, coming-soon paths, their topics, forks, milestones, unpublished courses, panels, auth
pages, progress cards or `?topic=` addresses. At most 50,000 URLs (the protocol's limit); beyond
that a warning is logged and the rest is left out.
"""

import logging
from datetime import UTC, datetime
from xml.sax.saxutils import escape as xml_escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.settings import Settings
from app.courses.models import Course
from app.live.models import LiveSession
from app.roadmaps.models import Path, Topic
from app.roadmaps.reserved import RESERVED_TOPIC_SLUG
from app.roadmaps.service import PUBLIC_STATUSES
from app.seo.brand import LANGUAGES, Lang
from app.seo.routes import STATIC_PAGES
from app.seo.structured_data import absolute_url
from app.site_sections import service as sections
from app.site_sections.keys import SectionKey
from app.trainers.models import Trainer

logger = logging.getLogger(__name__)

MAX_URLS = 50_000
_PER_QUERY = MAX_URLS // 2  # each address is two URLs (ar and en)

Address = tuple[str, datetime | None]  # (language-neutral path, last modified)


def _addresses(session: Session) -> list[Address]:
    """The public addresses: static pages first, then paths, trainers, courses, sessions.

    A hidden section (ADR 0015) leaves out its static page and its detail query.
    """
    hidden = sections.hidden_sections(session)
    found: list[Address] = [
        ("/" if not name else f"/{name}", None) for name in STATIC_PAGES if name not in hidden
    ]
    paths = session.execute(
        select(Path.slug, Path.updated_at)
        .where(Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(_PER_QUERY)
    ).all()
    found += [(f"/roadmaps/{slug}", updated) for slug, updated in paths]
    if SectionKey.trainers not in hidden:
        trainers = session.scalars(
            select(Trainer.slug)
            .where(Trainer.listed)
            .order_by(Trainer.display_order, Trainer.slug)
            .limit(_PER_QUERY)
        ).all()
        found += [(f"/trainers/{slug}", None) for slug in trainers]
    if SectionKey.courses not in hidden:
        courses = session.scalars(
            select(Course.slug)
            .where(Course.status == "published")
            .order_by(Course.display_order, Course.slug)
            .limit(_PER_QUERY)
        ).all()
        found += [(f"/courses/{slug}", None) for slug in courses]
    if SectionKey.live not in hidden:
        live = session.scalars(
            select(LiveSession.slug)
            .join(Path, Path.id == LiveSession.path_id)
            .where(Path.status.in_(PUBLIC_STATUSES))
            .order_by(LiveSession.starts_at, LiveSession.slug)
            .limit(_PER_QUERY)
        ).all()
        found += [(f"/live/{slug}", None) for slug in live]
    return found + _topic_addresses(session)


def _topic_addresses(session: Session) -> list[Address]:
    """Topic pages of live paths in route order, dated by their path's last change."""
    topics = session.execute(
        select(Path.slug, Topic.slug, Path.updated_at)
        .join(Topic, Topic.path_id == Path.id)
        .where(Path.status == "live", Topic.kind == "topic", Topic.slug != RESERVED_TOPIC_SLUG)
        .order_by(Path.display_order, Path.slug, Topic.step, Topic.step_position)
        .limit(_PER_QUERY)
    ).all()
    return [(f"/roadmaps/{path}/{topic}", updated) for path, topic, updated in topics]


def build_sitemap(session: Session, settings: Settings) -> str:
    """The sitemap XML for `settings.public_base_url`."""
    base = settings.public_base_url
    addresses = _addresses(session)
    if len(addresses) * 2 > MAX_URLS:
        logger.warning("sitemap capped at %d URLs; %d addresses exist", MAX_URLS, len(addresses))
        addresses = addresses[: MAX_URLS // 2]
    entries = [
        _url_element(base, lang, path, modified)
        for path, modified in addresses
        for lang in LANGUAGES
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(entries) + "\n</urlset>\n"
    )


def _url_element(base: str, lang: Lang, path: str, modified: datetime | None) -> str:
    """One `<url>`: this language's address, its three alternates and `lastmod` when known."""
    loc = absolute_url(base, lang, path)
    links = [
        ("ar", absolute_url(base, "ar", path)),
        ("en", absolute_url(base, "en", path)),
        ("x-default", absolute_url(base, "ar", path)),
    ]
    alternates = "".join(
        f'<xhtml:link rel="alternate" hreflang="{code}" href="{xml_escape(href)}"/>'
        for code, href in links
    )
    lastmod = (
        f"<lastmod>{modified.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}</lastmod>"
        if modified
        else ""
    )
    return f"<url><loc>{xml_escape(loc)}</loc>{lastmod}{alternates}</url>"
