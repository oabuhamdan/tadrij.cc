"""Trainer directory rules: who is listed, in what order, and what counts as an owned path."""

import logging

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.i18n import Localized
from app.core.media import InvalidMediaError, media_url
from app.core.pagination import Page, PageParams
from app.fields.models import Field
from app.fields.service import field_ref
from app.roadmaps.models import Path
from app.trainers.models import Trainer, TrainerExpertise
from app.trainers.schemas import OwnedPathRef, TrainerCard

logger = logging.getLogger(__name__)


def list_trainer_cards(
    session: Session, field_slug: str | None, page: PageParams
) -> Page[TrainerCard]:
    """One page of trainers, optionally of one field, in the team's display order.

    An unknown field slug gives an empty page. Expertise tags and owned paths load in one query
    each for the whole page. A trainer owns a path only while it is `live`; coming-soon and draft
    paths show no owner (roadmaps rule).
    """
    wanted: list[ColumnElement[bool]] = [Trainer.listed.is_(True)]
    if field_slug:
        wanted.append(Field.slug == field_slug)
    total = (
        session.scalar(select(func.count()).select_from(Trainer).join(Trainer.field).where(*wanted))
        or 0
    )
    trainers = session.scalars(
        select(Trainer)
        .join(Trainer.field)
        .options(joinedload(Trainer.field))
        .where(*wanted)
        .order_by(Trainer.display_order, Trainer.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    ids = [trainer.id for trainer in trainers]
    expertise = _expertise_by_trainer(session, ids)
    owned = _owned_paths_by_trainer(session, ids)
    return Page[TrainerCard](
        items=[_card(t, expertise.get(t.id, []), owned.get(t.id, [])) for t in trainers],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


def expertise_for(session: Session, trainer: Trainer) -> list[Localized]:
    """The expertise tags of one trainer in position order."""
    return _expertise_by_trainer(session, [trainer.id]).get(trainer.id, [])


def _expertise_by_trainer(session: Session, trainer_ids: list[int]) -> dict[int, list[Localized]]:
    """The expertise tags of the given trainers in position order, from one query."""
    rows = session.execute(
        select(TrainerExpertise.trainer_id, TrainerExpertise.label_ar, TrainerExpertise.label_en)
        .where(TrainerExpertise.trainer_id.in_(trainer_ids))
        .order_by(TrainerExpertise.trainer_id, TrainerExpertise.position)
    ).all()
    by_trainer: dict[int, list[Localized]] = {}
    for trainer_id, label_ar, label_en in rows:
        by_trainer.setdefault(trainer_id, []).append(Localized(ar=label_ar, en=label_en))
    return by_trainer


def _owned_paths_by_trainer(
    session: Session, trainer_ids: list[int]
) -> dict[int, list[OwnedPathRef]]:
    """The live paths each of the given trainers owns, in the catalogue's order, one query."""
    rows = session.execute(
        select(Path.owner_id, Path.slug, Path.title_ar, Path.title_en)
        .where(Path.owner_id.in_(trainer_ids), Path.status == "live")
        .order_by(Path.display_order, Path.slug)
    ).all()
    by_trainer: dict[int, list[OwnedPathRef]] = {}
    for owner_id, slug, title_ar, title_en in rows:
        if owner_id is None:
            continue
        ref = OwnedPathRef(slug=slug, title=Localized(ar=title_ar, en=title_en))
        by_trainer.setdefault(owner_id, []).append(ref)
    return by_trainer


def _card(
    trainer: Trainer, expertise: list[Localized], owned_paths: list[OwnedPathRef]
) -> TrainerCard:
    return TrainerCard(
        slug=trainer.slug,
        name=Localized(ar=trainer.name_ar, en=trainer.name_en),
        role=Localized(ar=trainer.role_ar, en=trainer.role_en),
        field=field_ref(trainer.field),
        portrait=trainer.portrait,
        photo_url=photo_url(trainer),
        expertise=expertise,
        owned_paths=owned_paths,
    )


def photo_url(trainer: Trainer) -> str | None:
    """The photo as a full URL; a stored value that is not valid is dropped and logged by slug."""
    if trainer.photo is None:
        return None
    try:
        return media_url(trainer.photo)
    except InvalidMediaError:
        logger.warning("trainer %s photo is not a valid media value", trainer.slug)
        return None
