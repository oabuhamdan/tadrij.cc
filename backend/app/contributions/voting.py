"""Useful votes: one per account on an accepted contribution, counted in the same transaction."""

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.contributions.models import Contribution, ContributionVote
from app.contributions.schemas import VoteState
from app.core import clock
from app.core.errors import ApiError
from app.roadmaps.models import Path, Topic


def set_vote(session: Session, contribution_id: int, account_id: int, on: bool) -> VoteState:
    """Set or clear the account's useful vote; repeating either changes nothing.

    Only accepted, not hidden contributions of a live path can be voted on (404 otherwise, so a
    draft is not revealed) and never your own (403 `forbidden`). The count moves only when a vote
    row was really inserted or deleted, so `useful_count` stays equal to the votes plus the
    seeded start.
    """
    contribution = session.execute(
        select(Contribution.account_id)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(
            Path.status == "live",
            Contribution.id == contribution_id,
            Contribution.status == "accepted",
            Contribution.hidden_at.is_(None),
        )
        .with_for_update()
    ).one_or_none()
    if contribution is None:
        raise ApiError(404, "contribution_not_found", "This contribution does not exist.")
    if contribution.account_id == account_id:
        raise ApiError(403, "forbidden", "You cannot vote for your own contribution.")
    if on:
        changed = _insert_vote(session, contribution_id, account_id)
    else:
        changed = _delete_vote(session, contribution_id, account_id)
    if changed:
        _move_count(session, contribution_id, 1 if on else -1)
    return VoteState(useful_count=_useful_count(session, contribution_id), voted=on)


def _insert_vote(session: Session, contribution_id: int, account_id: int) -> bool:
    statement = (
        insert(ContributionVote)
        .values(contribution_id=contribution_id, account_id=account_id, created_at=clock.now())
        .on_conflict_do_nothing()
        .returning(ContributionVote.contribution_id)
    )
    return session.scalar(statement) is not None


def _delete_vote(session: Session, contribution_id: int, account_id: int) -> bool:
    statement = (
        delete(ContributionVote)
        .where(
            ContributionVote.contribution_id == contribution_id,
            ContributionVote.account_id == account_id,
        )
        .returning(ContributionVote.contribution_id)
    )
    return session.scalar(statement) is not None


def _move_count(session: Session, contribution_id: int, step: int) -> None:
    session.execute(
        update(Contribution)
        .where(Contribution.id == contribution_id)
        .values(useful_count=Contribution.useful_count + step)
    )


def _useful_count(session: Session, contribution_id: int) -> int:
    return session.scalars(
        select(Contribution.useful_count).where(Contribution.id == contribution_id)
    ).one()
