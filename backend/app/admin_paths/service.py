"""The admin's path list, owner options and create (A03)."""

import logging
from datetime import date
from typing import Any

from sqlalchemy import Select, func, select, text
from sqlalchemy.orm import Session, aliased

from app.admin_paths import counts, go_live, review_rules
from app.admin_paths.schemas import (
    AdminPathCreateForm,
    AdminPathHours,
    AdminPathRow,
    AdminPathTrainerOption,
)
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.media import cover_url_or_none
from app.core.pagination import Page, PageParams
from app.fields.models import Field
from app.fields.service import field_ref, get_field_by_slug
from app.path_editor.topics_service import slugify
from app.roadmap_map.models import PathProfile
from app.roadmaps.models import Path
from app.trainers.models import Trainer

logger = logging.getLogger("tadrij.admin")

NEW_PATH_LOCK = 20_261_130  # serialises creates so the slug and display order stay unique


def trainer_option(trainer: Trainer | None) -> AdminPathTrainerOption | None:
    """The trainer as an option with `has_account`; None when there is no trainer."""
    if trainer is None:
        return None
    return AdminPathTrainerOption(
        slug=trainer.slug,
        name=Localized(ar=trainer.name_ar, en=trainer.name_en),
        has_account=trainer.user_id is not None,
    )


def list_paths(session: Session, page: PageParams) -> Page[AdminPathRow]:
    """Paths in catalogue order with owners and counts: four statements whatever the rows."""
    statement = select(Path).order_by(Path.display_order, Path.slug)
    rows = _rows(session, statement.limit(page.limit).offset(page.offset))
    total = session.scalar(select(func.count()).select_from(Path)) or 0
    return Page[AdminPathRow](items=rows, total=total, limit=page.limit, offset=page.offset)


def get_row(session: Session, path_id: int) -> AdminPathRow:
    """The admin row of one path."""
    return _rows(session, select(Path).where(Path.id == path_id))[0]


def list_owner_options(session: Session, page: PageParams) -> Page[AdminPathTrainerOption]:
    """Every trainer profile an owner or backup owner can be chosen from."""
    trainers = session.scalars(
        select(Trainer)
        .order_by(Trainer.display_order, Trainer.slug)
        .limit(page.limit)
        .offset(page.offset)
    )
    total = session.scalar(select(func.count()).select_from(Trainer)) or 0
    items = [option for trainer in trainers if (option := trainer_option(trainer))]
    return Page[AdminPathTrainerOption](
        items=items, total=total, limit=page.limit, offset=page.offset
    )


def create_path(session: Session, form: AdminPathCreateForm, actor_id: int) -> AdminPathRow:
    """Start a draft path at the end of the catalogue; its slug comes from the English title."""
    field_id = field_id_for(session, form.field)
    session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": NEW_PATH_LOCK})
    taken = set(session.scalars(select(Path.slug)))
    last_order = session.scalar(select(func.max(Path.display_order))) or 0
    now = clock.now()
    path = Path(
        slug=slugify(form.title.en, taken, "path"),
        title_ar=form.title.ar,
        title_en=form.title.en,
        summary_ar=form.summary.ar,
        summary_en=form.summary.en,
        status="draft",
        cover_url=form.cover_url,
        field_id=field_id,
        display_order=last_order + 1,
        created_at=now,
        updated_at=now,
    )
    session.add(path)
    session.flush()
    session.add(PathProfile(path_id=path.id, last_reviewed_on=None))
    session.flush()
    logger.info("admin.path_created path=%s actor=%s", path.id, actor_id)
    return get_row(session, path.id)


def field_id_for(session: Session, slug: str) -> int:
    """The id of the field `slug`; 422 `validation_error` with `field = invalid_choice` if none."""
    field = get_field_by_slug(session, slug)
    if field is None:
        raise ApiError(
            422, "validation_error", "Choose an existing field.", {"field": "invalid_choice"}
        )
    return field.id


def _rows(session: Session, paths: Select[Any]) -> list[AdminPathRow]:
    """Turn a path query into rows: one statement for the paths, one per count."""
    owner, backup = aliased(Trainer), aliased(Trainer)
    found = session.execute(
        paths.add_columns(PathProfile.last_reviewed_on, owner, backup, Field)
        .join(Field, Field.id == Path.field_id)
        .outerjoin(PathProfile, PathProfile.path_id == Path.id)
        .outerjoin(owner, owner.id == Path.owner_id)
        .outerjoin(backup, backup.id == Path.backup_owner_id)
    ).all()
    ids = [path.id for path, *_ in found]
    students, topics = counts.student_counts(session, ids), counts.topic_counts(session, ids)
    today = clock.today()
    return [
        _row(path, field, reviewed, owner_row, backup_row, today, students.get(path.id, 0), topics)
        for path, reviewed, owner_row, backup_row, field in found
    ]


def _row(
    path: Path,
    field: Field,
    reviewed: date | None,
    owner: Trainer | None,
    backup: Trainer | None,
    today: date,
    students: int,
    topics: dict[int, int],
) -> AdminPathRow:
    return AdminPathRow(
        slug=path.slug,
        title=Localized(ar=path.title_ar, en=path.title_en),
        status=path.status,
        field=field_ref(field),
        cover_url=cover_url_or_none(path.cover_url, f"path {path.slug}"),
        owner=trainer_option(owner),
        backup_owner=trainer_option(backup),
        audience=path.audience,
        hours=_hours(path),
        last_reviewed_on=reviewed,
        review_overdue=review_rules.is_overdue(path.status, reviewed, today),
        review_overdue_days=review_rules.overdue_days(path.status, reviewed, today),
        students=students,
        topics=topics.get(path.id, 0),
        go_live=go_live.go_live(
            path, topics.get(path.id, 0), None if owner is None else owner.listed, reviewed
        ),
    )


def _hours(path: Path) -> AdminPathHours | None:
    if path.hours_essentials is None or path.hours_practitioner is None:
        return None
    if path.hours_mastery is None:
        return None
    return AdminPathHours(
        essentials=path.hours_essentials,
        practitioner=path.hours_practitioner,
        mastery=path.hours_mastery,
    )
