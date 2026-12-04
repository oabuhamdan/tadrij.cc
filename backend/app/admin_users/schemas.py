"""Responses of the admin users directory (spec feature 1 `users-list`)."""

from datetime import date, datetime
from enum import IntEnum, StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StrictBool, StringConstraints

from app.auth.schemas import Email
from app.core.i18n import Localized
from app.core.pagination import Page
from app.trainers.models import SLUG_PATTERN

TOKEN_PATTERN = "^[A-Za-z0-9_-]+$"  # noqa: S105 - a URL-safe alphabet, not a secret


class RoleFilter(StrEnum):
    """The `role` query of the directory; `all` is no filter."""

    all = "all"
    student = "student"
    trainer = "trainer"
    owner = "owner"
    admin = "admin"


UserRole = Literal["admin", "trainer", "owner", "student"]
"""A role as the table shows it, in display order (ADR 0006)."""


class AdminUserOwnedPath(BaseModel):
    """A path an account owns, through its trainer profile."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class AdminUser(BaseModel):
    """One account as an admin sees it; the only place an email leaves the API besides sign-in."""

    model_config = ConfigDict(extra="forbid")

    id: int
    display_name: str
    email: str
    roles: list[UserRole]
    paths: list[AdminUserOwnedPath]
    created_at: datetime
    is_self: bool
    """True only on the signed-in admin's own row; the viewer elsewhere stays idless."""


class RoleCounts(BaseModel):
    """Accounts per filter pill, over every account whatever the search."""

    model_config = ConfigDict(extra="forbid")

    all: int
    student: int
    trainer: int
    owner: int
    admin: int


class UserPage(Page[AdminUser]):
    """A page of accounts plus the pill counts."""

    counts: RoleCounts


class RolesForm(BaseModel):
    """The full desired set of stored roles of an account (spec feature 2 `role-management`).

    `owner` is derived from path ownership and `student` is every account (ADR 0006), so
    neither can be set here.
    """

    model_config = ConfigDict(extra="forbid")

    trainer: StrictBool
    admin: StrictBool


class ProfileOption(BaseModel):
    """A trainer profile no account runs yet: an option of the invite form's select."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized


class InviteForm(BaseModel):
    """What "Invite a trainer" sends: the invitee's email and optionally a profile to link."""

    model_config = ConfigDict(extra="forbid")

    email: Email
    trainer_slug: Annotated[
        str | None, StringConstraints(min_length=1, max_length=64, pattern=SLUG_PATTERN)
    ] = None


class InvitationSent(BaseModel):
    """The created invitation as the admin sees it; the token only ever travels by email."""

    model_config = ConfigDict(extra="forbid")

    email: str
    expires_at: datetime
    trainer: ProfileOption | None


class AcceptForm(BaseModel):
    """The token from the invitation link, url-safe characters only."""

    model_config = ConfigDict(extra="forbid")

    token: Annotated[str, StringConstraints(min_length=1, max_length=128, pattern=TOKEN_PATTERN)]


class Accepted(BaseModel):
    """The invitation was accepted; `profile_linked` is false when it named no profile or the
    profile was taken meanwhile."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["accepted"] = "accepted"
    profile_linked: bool


class OverviewDays(IntEnum):
    """The overview's period buttons: 7, 30 or 90 days."""

    week = 7
    month = 30
    quarter = 90


class Kpi(BaseModel):
    """One overview card: the headline `value`, its `change` and the per-day `series`.

    `change` is an absolute count when `change_is_percent` is false (accounts), else an integer
    percent against the previous period, or None when that period had nothing to compare with.
    """

    model_config = ConfigDict(extra="forbid")

    value: int
    change: int | None
    change_is_percent: bool
    series: list[int]


class OverviewKpis(BaseModel):
    """The four overview cards."""

    model_config = ConfigDict(extra="forbid")

    accounts: Kpi
    joined: Kpi
    courses_tracked: Kpi
    lessons_finished: Kpi


class DailyPoint(BaseModel):
    """One calendar day (platform time zone) of the daily chart."""

    model_config = ConfigDict(extra="forbid")

    date: date
    joined: int
    lessons_finished: int


class People(BaseModel):
    """ "Who is on Tadrij": the directory's role counts under their overview names."""

    model_config = ConfigDict(extra="forbid")

    students: int
    trainers: int
    owners: int
    admins: int


class PathOwner(BaseModel):
    """A path's owner by public trainer-profile name (never an account name)."""

    model_config = ConfigDict(extra="forbid")

    name: Localized


class PathHealth(BaseModel):
    """One row of the path-health table."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    cover_url: str | None
    status: str
    owner: PathOwner | None
    topic_count: int
    published_course_count: int


class Attention(BaseModel):
    """What waits for an admin decision."""

    model_config = ConfigDict(extra="forbid")

    courses_in_review: int


class Overview(BaseModel):
    """Platform statistics for the last `days` days ending `today` (spec feature 4)."""

    model_config = ConfigDict(extra="forbid")

    days: int
    today: date
    kpis: OverviewKpis
    daily: list[DailyPoint]
    people: People
    paths: list[PathHealth]
    attention: Attention
