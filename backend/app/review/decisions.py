"""Answering a contribution (decide) and taking the answer back (undo).

Rules: design O06 and the spec's "Rules written by a decision". Both run on one row lock so a
double click or two owners decide once; the caller commits through the request session.
"""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.contributions.models import Contribution
from app.contributions.submission import OPEN_LINK_INDEX
from app.core.errors import ApiError
from app.review import rules
from app.review.queue import can_undo, is_waiting_row
from app.review.schemas import DecisionIn
from app.roadmaps.models import Topic

_STATUS_OF = {
    "accept": "accepted",
    "request_changes": "changes_requested",
    "duplicate": "duplicate",
    "decline": "declined",
}
_NOTE_REQUIRED = ("request_changes", "decline")


def _lock(session: Session, path_id: int, contribution_id: int) -> Contribution:
    """The not-hidden contribution of this path, locked; any other id is a 404."""
    row = session.scalars(
        select(Contribution)
        .join(Topic, Topic.id == Contribution.topic_id)
        .where(
            Contribution.id == contribution_id,
            Topic.path_id == path_id,
            Contribution.hidden_at.is_(None),
        )
        .with_for_update(of=Contribution)
    ).one_or_none()
    if row is None:
        raise ApiError(404, "contribution_not_found", "This contribution does not exist.")
    return row


def decide(
    session: Session,
    path_id: int,
    contribution_id: int,
    reviewer_id: int,
    form: DecisionIn,
    now: datetime,
) -> Contribution:
    """Apply one decision to a waiting contribution (409 `not_waiting` otherwise)."""
    if form.decision in _NOTE_REQUIRED and form.note is None:
        raise ApiError(
            422,
            "note_required",
            "Write the reason the author will read.",
            {"note": "required"},
        )
    row = _lock(session, path_id, contribution_id)
    if not is_waiting_row(row, now):
        raise ApiError(409, "not_waiting", "This suggestion has already been handled.")
    row.reviewed_by_account_id = reviewer_id
    if form.decision == "snooze":
        row.status = "snoozed"
        row.snoozed_until = now + timedelta(days=rules.SNOOZE_DAYS)
        row.reviewer_note = None
    else:
        row.status = _STATUS_OF[form.decision]
        row.decided_at = now
        row.snoozed_until = None
        row.reviewer_note = form.note
    session.flush()
    return row


def undo(
    session: Session, path_id: int, contribution_id: int, reviewer_id: int, now: datetime
) -> Contribution:
    """Put the caller's last decision back to `in_review` within the undo window."""
    row = _lock(session, path_id, contribution_id)
    if not can_undo(row, reviewer_id, now):
        raise ApiError(409, "not_undoable", "This decision can no longer be undone.")
    row.status = "in_review"
    row.reviewer_note = None
    row.decided_at = None
    row.reviewed_by_account_id = None
    row.snoozed_until = None
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError as error:
        if OPEN_LINK_INDEX not in str(error.orig):
            raise
        # The author sent the same link again after a decline or duplicate.
        raise ApiError(409, "not_undoable", "This decision can no longer be undone.") from None
    return row
