"""Community endpoints: read accepted contributions (public), mark one useful (signed in)."""

import re
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.auth import sessions
from app.auth.policies import CurrentAccountDep
from app.contributions import community, voting
from app.contributions.schemas import CommunityPage, VoteState
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.pagination import PageParams
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["contributions"])

MAX_SLUG_LENGTH = 64
DEFAULT_LIMIT = 12
MAX_LIMIT = 50
MAX_ID = 2**31 - 1

_SLUG = re.compile(SLUG_PATTERN)
TopicQuery = Annotated[
    str | None, Query(min_length=1, max_length=MAX_SLUG_LENGTH, pattern=SLUG_PATTERN)
]
DepthQuery = Annotated[int | None, Query(ge=1, le=3)]
ContributionId = Annotated[int, Path(ge=1, le=MAX_ID)]


class CommunityPageParams(PageParams):
    """`?limit=1..50` (default 12) and `?offset`: the community list is shorter than others."""

    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
        offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
    ) -> None:
        super().__init__(limit=limit, offset=offset)


@router.get("/paths/{slug}/contributions", dependencies=[Depends(public)])
def list_contributions(
    slug: str,
    request: Request,
    session: SessionDep,
    page: Annotated[CommunityPageParams, Depends()],
    topic: TopicQuery = None,
    depth: DepthQuery = None,
) -> CommunityPage:
    """Accepted contributions of a live path, optionally of one topic and level; a visitor
    sees `voted` false, a signed-in viewer their own votes."""
    result = None
    if len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug):
        account = sessions.account_for(session, request)
        result = community.list_accepted(
            session, slug, topic, depth, page, account.id if account else None
        )
    if result is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return result


@router.put("/contributions/{contribution_id}/useful")
def mark_useful(
    session: SessionDep, account: CurrentAccountDep, contribution_id: ContributionId
) -> VoteState:
    """Mark an accepted contribution useful; repeating it changes nothing."""
    return voting.set_vote(session, contribution_id, account.id, on=True)


@router.delete("/contributions/{contribution_id}/useful")
def unmark_useful(
    session: SessionDep, account: CurrentAccountDep, contribution_id: ContributionId
) -> VoteState:
    """Remove your useful mark; repeating it changes nothing."""
    return voting.set_vote(session, contribution_id, account.id, on=False)
