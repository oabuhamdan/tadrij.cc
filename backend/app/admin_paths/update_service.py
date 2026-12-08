"""Changing a path's owner, backup owner, status, audience, hours and review date (A03)."""

import logging
import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.admin_paths import go_live, service
from app.admin_paths.schemas import (
    FIRST_REVIEW_DATE,
    AdminPathHours,
    AdminPathRow,
    AdminPathUpdateForm,
)
from app.core import clock
from app.core.errors import ApiError
from app.path_editor.lookup import lock_path
from app.roadmap_map.models import PathProfile
from app.roadmaps.models import Path
from app.trainers.models import SLUG_PATTERN, Trainer

logger = logging.getLogger("tadrij.admin")

MAX_SLUG_LENGTH = 64
MAX_HOURS = 2000
_SLUG = re.compile(SLUG_PATTERN)


def update_path(
    session: Session, slug: str, form: AdminPathUpdateForm, actor_id: int
) -> AdminPathRow:
    """Apply the sent fields in one transaction, then check the path as a whole."""
    path = _locked_path(session, slug)
    changed = sorted(form.model_fields_set)
    if "owner" in form.model_fields_set:
        path.owner_id = _trainer_id(session, form.owner)
    if "backup_owner" in form.model_fields_set:
        path.backup_owner_id = _trainer_id(session, form.backup_owner)
    if form.title is not None:
        path.title_ar, path.title_en = form.title.ar, form.title.en
    if form.summary is not None:
        path.summary_ar, path.summary_en = form.summary.ar, form.summary.en
    if form.field is not None:
        path.field_id = service.field_id_for(session, form.field)
    if "cover_url" in form.model_fields_set:
        path.cover_url = form.cover_url
    if form.status is not None:
        path.status = form.status
    if form.audience is not None:
        path.audience = form.audience
    if form.hours is not None:
        _set_hours(path, form.hours)
    if form.reviewed_on is not None:
        _record_review(session, path.id, form.reviewed_on)
    _check_owners(path)
    _check_complete(path)
    path.updated_at = clock.now()
    session.flush()
    logger.info(
        "admin.path_updated path=%s actor=%s fields=%s", path.id, actor_id, ",".join(changed)
    )
    return service.get_row(session, path.id)


def _locked_path(session: Session, slug: str) -> Path:
    """The path `slug` locked for this change; 404 `path_not_found` when unknown or malformed."""
    found = None
    if len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug):
        found = session.scalar(select(Path.id).where(Path.slug == slug))
    if found is None:
        raise ApiError(404, "path_not_found", "This path does not exist.")
    lock_path(session, found)
    return session.execute(select(Path).where(Path.id == found)).scalar_one()


def _trainer_id(session: Session, slug: str | None) -> int | None:
    """The id of the trainer profile `slug`, None for no one; 404 `trainer_not_found`."""
    if slug is None:
        return None
    trainer_id = session.scalar(select(Trainer.id).where(Trainer.slug == slug))
    if trainer_id is None:
        raise ApiError(404, "trainer_not_found", "This trainer does not exist.", {"owner": slug})
    return trainer_id


def _set_hours(path: Path, hours: AdminPathHours) -> None:
    """Store the hours when 1 <= essentials <= practitioner <= mastery <= 2000."""
    ordered = 1 <= hours.essentials <= hours.practitioner <= hours.mastery <= MAX_HOURS
    if not ordered:
        raise ApiError(
            422,
            "invalid_hours",
            "Hours go from 1 up to 2000 and never get smaller at a deeper depth.",
            {"hours": "Hours must grow with depth."},
        )
    path.hours_essentials = hours.essentials
    path.hours_practitioner = hours.practitioner
    path.hours_mastery = hours.mastery


def _record_review(session: Session, path_id: int, reviewed_on: date) -> None:
    """Set the last review date; not in the future and not before 2020."""
    if reviewed_on > clock.today() or reviewed_on < FIRST_REVIEW_DATE:
        raise ApiError(
            422,
            "invalid_review_date",
            "The review date cannot be in the future or before 2020.",
            {"reviewed_on": "Choose a date from 2020 up to today."},
        )
    session.execute(
        insert(PathProfile)
        .values(path_id=path_id, last_reviewed_on=reviewed_on)
        .on_conflict_do_update(
            index_elements=[PathProfile.path_id], set_={"last_reviewed_on": reviewed_on}
        )
    )


def _check_owners(path: Path) -> None:
    """A backup needs an owner and must be another trainer (also a database check)."""
    if path.backup_owner_id is None:
        return
    if path.owner_id is None:
        raise ApiError(
            422,
            "backup_without_owner",
            "A backup owner needs an owner.",
            {"backup_owner": "Choose an owner first."},
        )
    if path.backup_owner_id == path.owner_id:
        raise ApiError(
            422,
            "backup_same_as_owner",
            "The backup owner must be someone other than the owner.",
            {"backup_owner": "Choose a different trainer."},
        )


_NEEDS = {"owner": "an owner", "audience": "an audience", "hours": "hours"}


def _check_complete(path: Path) -> None:
    """A live path needs an owner, an audience and hours; 409 `path_incomplete` names the gaps."""
    if path.status != "live":
        return
    gaps = go_live.missing(path)
    if gaps:
        fields: dict[str, str] = {name: f"A live path needs {_NEEDS[name]}." for name in gaps}
        raise ApiError(409, "path_incomplete", "This path is not ready to be live.", fields)
