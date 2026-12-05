"""What each share preview says, read from public rows only.

Each loader returns a `Preview` (the card and a cache key that changes whenever the source
does) or `None` for a page that has no preview: unknown, draft and coming-soon paths. Queries
are fixed: path 1, topic 2, trainer 1, site 0, progress card 7.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.fields.models import Field
from app.progress_share import service as progress_service
from app.progress_share import wording
from app.roadmaps.models import Path, Topic
from app.seo.brand import Brand, Lang
from app.seo.og_image import Card
from app.seo.routes import is_slug
from app.trainers.models import Trainer

TOPIC_POSITION: dict[Lang, str] = {"ar": "الموضوع {n} من {m}", "en": "Topic {n} of {m}"}
SEPARATOR = " · "


@dataclass(frozen=True)
class Preview:
    """A card and the key under which its image is cached (kind, slugs, source version, text)."""

    card: Card
    key: tuple[str, ...]


def _text(row: object, name: str, lang: Lang) -> str:
    value: str = getattr(row, f"{name}_{lang}")
    return value


def _stamp(moment: datetime) -> str:
    return moment.isoformat()


def site_preview(brand: Brand, lang: Lang) -> Preview:
    """The default card: the brand tagline (the brand name is always drawn)."""
    return Preview(Card(brand.tagline(lang)), ("site", lang, brand.tagline(lang)))


def path_preview(session: Session, slug: str, lang: Lang) -> Preview | None:
    """A live path: its title, then field and owner. `updated_at` is part of the key."""
    if not is_slug(slug):
        return None
    row = session.execute(
        select(Path, Field, Trainer)
        .join(Field, Field.id == Path.field_id)
        .outerjoin(Trainer, Trainer.id == Path.owner_id)
        .where(Path.slug == slug, Path.status == "live")
    ).one_or_none()
    if row is None:
        return None
    path, field, owner = row
    parts = [_text(field, "name", lang)]
    if owner is not None and owner.listed:
        parts.append(_text(owner, "name", lang))
    card = Card(_text(path, "title", lang), SEPARATOR.join(parts))
    return Preview(card, ("path", slug, lang, _stamp(path.updated_at), card.title, card.subline))


def topic_preview(session: Session, path_slug: str, topic_slug: str, lang: Lang) -> Preview | None:
    """A topic of a live path: its title, then the path title and "Topic n of m"."""
    if not (is_slug(path_slug) and is_slug(topic_slug)):
        return None
    path = session.scalars(
        select(Path).where(Path.slug == path_slug, Path.status == "live")
    ).first()
    if path is None:
        return None
    topics = session.execute(
        select(Topic.slug, Topic.title_ar, Topic.title_en)
        .where(Topic.path_id == path.id, Topic.kind == "topic")
        .order_by(Topic.step, Topic.step_position)
    ).all()
    position = next((n for n, (slug, _, _) in enumerate(topics, 1) if slug == topic_slug), None)
    if position is None:
        return None
    title = topics[position - 1][1 if lang == "ar" else 2]
    place = TOPIC_POSITION[lang].format(n=position, m=len(topics))
    card = Card(title, f"{_text(path, 'title', lang)}{SEPARATOR}{place}")
    key = ("topic", path_slug, topic_slug, lang, _stamp(path.updated_at), card.title, card.subline)
    return Preview(card, key)


def progress_preview(session: Session, token: str, lang: Lang) -> Preview | None:
    """A shared progress card: "<first name> reached <Level> in <path>" (or the percent) with
    the field below. Read live (2 + 6 queries); an unknown or revoked token has none."""
    card = progress_service.public_card(session, token)
    if card is None:
        return None
    path_title = card.path.title.ar if lang == "ar" else card.path.title.en
    field = card.field.name.ar if lang == "ar" else card.field.name.en
    title = wording.headline(lang, card.first_name, card.reached_depth, card.percent, path_title)
    return Preview(Card(title, field), ("progress", token, lang, title, field))


def trainer_preview(session: Session, slug: str, lang: Lang) -> Preview | None:
    """A trainer: their name, then role and field."""
    if not is_slug(slug):
        return None
    row = session.execute(
        select(Trainer, Field)
        .join(Field, Field.id == Trainer.field_id)
        .where(Trainer.slug == slug, Trainer.listed)
    ).one_or_none()
    if row is None:
        return None
    trainer, field = row
    subline = f"{_text(trainer, 'role', lang)}{SEPARATOR}{_text(field, 'name', lang)}"
    card = Card(_text(trainer, "name", lang), subline)
    return Preview(card, ("trainer", slug, lang, _stamp(trainer.created_at), card.title, subline))
