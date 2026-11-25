"""Responses of the admin users directory (spec feature 1 `users-list`)."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictBool

from app.core.i18n import Localized
from app.core.pagination import Page


class RoleFilter(StrEnum):
    """The `role` query of the directory; `all` is no filter."""

    all = "all"
    student = "student"
    trainer = "trainer"
    owner = "owner"
    admin = "admin"


UserRole = Literal["admin", "trainer", "owner", "student"]
"""A role as the table shows it, in display order (ADR 0006)."""


class OwnedPath(BaseModel):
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
    paths: list[OwnedPath]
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
