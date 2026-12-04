"""Field rules: listing with counts, create, rename and reorder, and delete only when unused."""

import logging
import re
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select, text
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.fields.models import SLUG_PATTERN, Field
from app.fields.schemas import (
    AdminFieldRow,
    FieldCreateForm,
    FieldRef,
    FieldRow,
    FieldUpdateForm,
)
from app.path_editor.topics_service import slugify
from app.roadmaps.models import Path
from app.trainers.models import Trainer

logger = logging.getLogger("tadrij.admin")

MAX_SLUG_LENGTH = 64
NEW_FIELD_LOCK = 20_261_201  # serialises creates so the slug and display order stay unique
PUBLIC_STATUSES = ("live", "coming_soon")
_SLUG = re.compile(SLUG_PATTERN)


def get_field_by_slug(session: Session, slug: str) -> Field | None:
    """The field with `slug`, or None when it is unknown or malformed (never reaches the DB)."""
    if len(slug) > MAX_SLUG_LENGTH or not _SLUG.fullmatch(slug):
        return None
    return session.scalar(select(Field).where(Field.slug == slug))


def field_ref(field: Field) -> FieldRef:
    """The `{slug, name}` a path or trainer card shows for its field."""
    return FieldRef(slug=field.slug, name=_name(field))


def list_fields(session: Session, page: PageParams) -> Page[FieldRow]:
    """One page of fields in display order with the count of their visible paths, one query."""
    rows = session.execute(_with_counts(_one_page(page))).all()
    return Page[FieldRow](
        items=[FieldRow(slug=f.slug, name=_name(f), path_count=visible) for f, visible, *_ in rows],
        total=_total(session),
        limit=page.limit,
        offset=page.offset,
    )


def list_admin_fields(session: Session, page: PageParams) -> Page[AdminFieldRow]:
    """One page of fields for the admin, with trainer and draft-path counts, one query."""
    rows = session.execute(_with_counts(_one_page(page))).all()
    return Page[AdminFieldRow](
        items=[_admin_row(*row) for row in rows],
        total=_total(session),
        limit=page.limit,
        offset=page.offset,
    )


def create_field(session: Session, form: FieldCreateForm, actor_id: int) -> AdminFieldRow:
    """Add a field at the end; its slug comes from the English name."""
    session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": NEW_FIELD_LOCK})
    taken = set(session.scalars(select(Field.slug)))
    last_order = session.scalar(select(func.max(Field.display_order))) or 0
    now = clock.now()
    field = Field(
        slug=slugify(form.name.en, taken, "field"),
        name_ar=form.name.ar,
        name_en=form.name.en,
        display_order=last_order + 1,
        created_at=now,
        updated_at=now,
    )
    session.add(field)
    session.flush()
    logger.info("admin.field_created field=%s actor=%s", field.id, actor_id)
    return _admin_row_of(session, field.id)


def update_field(
    session: Session, slug: str, form: FieldUpdateForm, actor_id: int
) -> AdminFieldRow:
    """Rename and/or move a field; 404 `field_not_found` for an unknown or malformed slug."""
    field = _existing(session, slug)
    if form.name is not None:
        field.name_ar, field.name_en = form.name.ar, form.name.en
    if form.display_order is not None:
        field.display_order = form.display_order
    field.updated_at = clock.now()
    session.flush()
    logger.info(
        "admin.field_updated field=%s actor=%s fields=%s",
        field.id,
        actor_id,
        ",".join(sorted(form.model_fields_set)),
    )
    return _admin_row_of(session, field.id)


def delete_field(session: Session, slug: str, actor_id: int) -> None:
    """Delete an unused field; 409 `field_in_use` names what still uses it.

    The row is locked first: a path or trainer insert takes a shared lock on it through its
    foreign key, so none can slip in between the count and the delete.
    """
    found = _existing(session, slug)
    field = session.execute(
        select(Field).where(Field.id == found.id).with_for_update()
    ).scalar_one()
    in_use = {
        "paths": session.scalar(select(func.count()).where(Path.field_id == field.id)) or 0,
        "trainers": session.scalar(select(func.count()).where(Trainer.field_id == field.id)) or 0,
    }
    if any(in_use.values()):
        raise ApiError(
            409,
            "field_in_use",
            "This field still has paths or trainers.",
            {name: str(count) for name, count in in_use.items() if count},
        )
    session.delete(field)
    session.flush()
    logger.info("admin.field_deleted field=%s actor=%s", field.id, actor_id)


def _existing(session: Session, slug: str) -> Field:
    field = get_field_by_slug(session, slug)
    if field is None:
        raise ApiError(404, "field_not_found", "This field does not exist.")
    return field


def _name(field: Field) -> Localized:
    return Localized(ar=field.name_ar, en=field.name_en)


def _one_page(page: PageParams) -> Select[Any]:
    """Fields in display order, cut to the page."""
    ordered = select(Field).order_by(Field.display_order, Field.slug)
    return ordered.limit(page.limit).offset(page.offset)


def _total(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Field)) or 0


def _with_counts(fields: Select[Any]) -> Select[Any]:
    """Add the visible-path, draft-path and trainer counts of each field as scalar subqueries."""

    def paths_where(*conditions: ColumnElement[bool]) -> ColumnElement[int]:
        return select(func.count()).where(Path.field_id == Field.id, *conditions).scalar_subquery()

    trainers = select(func.count()).where(Trainer.field_id == Field.id).scalar_subquery()
    return fields.add_columns(
        paths_where(Path.status.in_(PUBLIC_STATUSES)),
        paths_where(Path.status == "draft"),
        trainers,
    )


def _admin_row(field: Field, visible: int, drafts: int, trainers: int) -> AdminFieldRow:
    return AdminFieldRow(
        slug=field.slug,
        name=_name(field),
        path_count=visible,
        display_order=field.display_order,
        trainer_count=trainers,
        draft_path_count=drafts,
    )


def _admin_row_of(session: Session, field_id: int) -> AdminFieldRow:
    row = session.execute(_with_counts(select(Field).where(Field.id == field_id))).one()
    return _admin_row(*row)
