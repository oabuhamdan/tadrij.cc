"""Access policies by role (spec feature 3 `roles`; README.md "Auth and access").

A route opts in with `dependencies=[Depends(require_admin)]`, or takes the signed-in account
as a parameter, `account: CurrentAccountDep`. Ownership checks (a path's owner) are the
item that links paths to owners (spec Deferred).
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from app.auth import sessions
from app.auth.schemas import Role
from app.core.access import access_policy
from app.core.db import SessionDep
from app.core.errors import ApiError


@dataclass(frozen=True)
class CurrentAccount:
    """The signed-in account as a route sees it: never its email or password hash."""

    id: int
    display_name: str
    roles: frozenset[Role]


@access_policy
def require_student(request: Request, session: SessionDep) -> CurrentAccount:
    """Any signed-in account (every account is a student, ADR 0006); 401 `not_signed_in`
    for a visitor or an expired session."""
    account = sessions.account_for(session, request)
    if account is None:
        raise ApiError(401, "not_signed_in", "Sign in to continue.")
    return CurrentAccount(id=account.id, display_name=account.display_name, roles=account.roles)


CurrentAccountDep = Annotated[CurrentAccount, Depends(require_student)]
"""The signed-in account; a route taking it is guarded by `require_student`."""


@access_policy
def require_admin(account: CurrentAccountDep) -> CurrentAccount:
    """A signed-in account with the `admin` role; 401 when signed out, 403 `forbidden`
    otherwise."""
    if Role.admin not in account.roles:
        raise ApiError(403, "forbidden", "You do not have access to this.")
    return account
