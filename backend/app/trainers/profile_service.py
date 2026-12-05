"""Trainer profile rules: one trainer with bio, links and the live paths they own."""

import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.media import InvalidUserUrlError, validate_user_url
from app.fields.service import field_ref
from app.roadmaps.models import Path, Topic
from app.trainers import service
from app.trainers.models import LINK_KINDS, SLUG_PATTERN, Trainer, TrainerLink
from app.trainers.schemas import TrainerLinkOut, TrainerOwnedPath, TrainerProfile, TrainerTopicRef

logger = logging.getLogger(__name__)

MAX_SLUG_LENGTH = 64


def get_trainer_profile(session: Session, slug: str) -> TrainerProfile:
    """The profile of the trainer with `slug`, or 404 `trainer_not_found`.

    Runs a fixed number of queries (trainer, tags, links, paths, topics) however many paths the
    trainer owns. Only live paths and `topic` stops are returned (roadmaps rule).
    """
    trainer = _find(session, slug)
    return TrainerProfile(
        slug=trainer.slug,
        name=Localized(ar=trainer.name_ar, en=trainer.name_en),
        role=Localized(ar=trainer.role_ar, en=trainer.role_en),
        field=field_ref(trainer.field),
        portrait=trainer.portrait,
        photo_url=service.photo_url(trainer),
        expertise=service.expertise_for(session, trainer),
        years_experience=trainer.years_experience,
        bio=_bio(trainer),
        links=_links(session, trainer),
        owned_paths=_owned_paths(session, trainer.id),
    )


def _find(session: Session, slug: str) -> Trainer:
    """The trainer, or the not-found error (a malformed slug never reaches the database)."""
    trainer = None
    if len(slug) <= MAX_SLUG_LENGTH and re.fullmatch(SLUG_PATTERN, slug):
        trainer = session.scalar(
            select(Trainer)
            .options(joinedload(Trainer.field))
            .where(Trainer.slug == slug, Trainer.listed)
        )
    if trainer is None:
        raise ApiError(404, "trainer_not_found", "This trainer was not found.")
    return trainer


def _bio(trainer: Trainer) -> Localized | None:
    if trainer.bio_ar is None or trainer.bio_en is None:
        return None
    return Localized(ar=trainer.bio_ar, en=trainer.bio_en)


def _links(session: Session, trainer: Trainer) -> list[TrainerLinkOut]:
    """The https links in kind order; a stored value that fails the URL check is dropped, logged."""
    rows = session.scalars(select(TrainerLink).where(TrainerLink.trainer_id == trainer.id)).all()
    ordered = sorted(rows, key=lambda row: LINK_KINDS.index(row.kind))
    links: list[TrainerLinkOut] = []
    for row in ordered:
        try:
            links.append(TrainerLinkOut(kind=row.kind, url=validate_user_url(row.url)))
        except InvalidUserUrlError:
            logger.warning("trainer %s has an invalid %s link", trainer.slug, row.kind)
    return links


def _owned_paths(session: Session, trainer_id: int) -> list[TrainerOwnedPath]:
    """The trainer's live paths in catalogue order, each with its topic stops, in two queries."""
    paths = session.execute(
        select(Path.id, Path.slug, Path.title_ar, Path.title_en, Path.summary_ar, Path.summary_en)
        .where(Path.owner_id == trainer_id, Path.status == "live")
        .order_by(Path.display_order, Path.slug)
    ).all()
    topics = _topics_by_path(session, [row.id for row in paths])
    return [
        TrainerOwnedPath(
            slug=row.slug,
            title=Localized(ar=row.title_ar, en=row.title_en),
            summary=Localized(ar=row.summary_ar, en=row.summary_en),
            topic_count=len(topics.get(row.id, [])),
            topics=topics.get(row.id, []),
        )
        for row in paths
    ]


def _topics_by_path(session: Session, path_ids: list[int]) -> dict[int, list[TrainerTopicRef]]:
    """The `topic` stops of the given paths in route order (step, then position)."""
    rows = session.execute(
        select(Topic.path_id, Topic.slug, Topic.title_ar, Topic.title_en)
        .where(Topic.path_id.in_(path_ids), Topic.kind == "topic")
        .order_by(Topic.path_id, Topic.step, Topic.step_position)
    ).all()
    by_path: dict[int, list[TrainerTopicRef]] = {}
    for path_id, slug, title_ar, title_en in rows:
        by_path.setdefault(path_id, []).append(
            TrainerTopicRef(slug=slug, title=Localized(ar=title_ar, en=title_en))
        )
    return by_path
