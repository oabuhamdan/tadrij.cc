"""Community endpoints: read accepted contributions (public), mark one useful (signed in)."""

import re
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.auth import sessions
from app.auth.policies import CurrentAccountDep
from app.contributions import community, overview, submission, voting
from app.contributions.schemas import (
    CommunityPage,
    ContributionEdit,
    ContributionIn,
    MyContribution,
    MyContributionsPage,
    PathOverview,
    RecentContributions,
    TargetPath,
    VoteState,
)
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.pagination import PageParams
from app.core.rate_limit import enforce_limit, rate_limit
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["contributions"])

MAX_SLUG_LENGTH = 64
DEFAULT_LIMIT = 12
MAX_LIMIT = 50
MAX_ID = 2**31 - 1
IP_SENDS_PER_MINUTE = 20
ACCOUNT_SENDS_PER_MINUTE = 5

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


@router.get("/paths/{slug}/contributions/overview", dependencies=[Depends(public)])
def path_overview(slug: str, session: SessionDep) -> PathOverview:
    """Owner, numbers, top contributors of the last 30 days and the topics with accepted
    contributions for a live path; one 404 for a malformed, unknown or not live path."""
    result = None
    if len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug):
        result = overview.path_overview(session, slug)
    if result is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return result


@router.get("/contributions/recent", dependencies=[Depends(public)])
def recent_contributions(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=6)] = 3
) -> RecentContributions:
    """The latest accepted contributions across live paths, for the Home section."""
    return overview.recent_accepted(session, limit)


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


def limit_account_sends(request: Request, account: CurrentAccountDep) -> None:
    """At most 5 sends a minute per account (the session's, never a body value)."""
    enforce_limit(request, "contribute-account", str(account.id), ACCOUNT_SENDS_PER_MINUTE)


@router.post(
    "/paths/{slug}/topics/{topic_slug}/contributions",
    status_code=201,
    dependencies=[
        Depends(rate_limit("contribute", per_minute=IP_SENDS_PER_MINUTE)),
        Depends(limit_account_sends),
    ],
)
def create_contribution(
    session: SessionDep,
    account: CurrentAccountDep,
    body: ContributionIn,
    slug: str,
    topic_slug: str,
) -> MyContribution:
    """Send a suggestion for one level of a topic; it starts `in_review`. A malformed slug is
    simply an unknown path or topic (404)."""
    return submission.submit(session, account.id, slug, topic_slug, body)


@router.get("/contributions/targets")
def list_targets(session: SessionDep, account: CurrentAccountDep) -> list[TargetPath]:
    """The live paths and topics a suggestion can be made for (the form's selects)."""
    return submission.targets(session)


@router.get("/me/contributions")
def list_my_contributions(
    session: SessionDep,
    account: CurrentAccountDep,
    page: Annotated[PageParams, Depends()],
    status: Annotated[submission.StatusFilter, Query()] = "all",
) -> MyContributionsPage:
    """The signed-in student's own contributions, newest first, with the tab counts."""
    return submission.my_contributions(session, account.id, status, page)


@router.post(
    "/me/contributions/{contribution_id}/resend",
    dependencies=[
        Depends(rate_limit("contribute", per_minute=IP_SENDS_PER_MINUTE)),
        Depends(limit_account_sends),
    ],
)
def resend_contribution(
    session: SessionDep,
    account: CurrentAccountDep,
    contribution_id: ContributionId,
    body: ContributionEdit | None = None,
) -> MyContribution:
    """Edit (optionally) and resend one of my contributions that needs changes; it shares the
    send rate limit."""
    return submission.resend(session, account.id, contribution_id, body)
