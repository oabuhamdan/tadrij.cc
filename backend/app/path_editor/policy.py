"""Access policies of the owner API: who may edit which path (spec "Access policy")."""

import re
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select

from app.auth.policies import CurrentAccount, CurrentAccountDep
from app.auth.schemas import Role
from app.core.access import access_policy
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.roadmaps import ownership
from app.roadmaps.models import Path
from app.trainers.models import SLUG_PATTERN

_SLUG = re.compile(SLUG_PATTERN)
MAX_SLUG_LENGTH = 64


@dataclass(frozen=True)
class EditablePath:
    """The path an owner or admin may edit; services take its id, never one from the URL."""

    id: int
    slug: str
    status: str


def _forbidden() -> ApiError:
    return ApiError(403, "forbidden", "You do not have access to this.")


@access_policy
def require_owner(account: CurrentAccountDep, session: SessionDep) -> CurrentAccount:
    """A signed-in account that owns at least one path; 401 when signed out, else 403."""
    if not ownership.owns_any_path(session, account.id):
        raise _forbidden()
    return account


@access_policy
def require_path_editor(slug: str, account: CurrentAccountDep, session: SessionDep) -> EditablePath:
    """The path `slug` when the account owns it or is an admin.

    Anyone else gets 403 whether or not the slug exists (no oracle); an admin gets 404
    `path_not_found` for an unknown or malformed slug.
    """
    is_admin = Role.admin in account.roles
    row = None
    if len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug):
        row = session.execute(
            select(Path.id, Path.slug, Path.status).where(Path.slug == slug)
        ).one_or_none()
    if row is None:
        if is_admin:
            raise ApiError(404, "path_not_found", "This path does not exist.")
        raise _forbidden()
    if not is_admin and ownership.owner_account_id(session, row.id) != account.id:
        raise _forbidden()
    return EditablePath(id=row.id, slug=row.slug, status=row.status)


EditablePathDep = Annotated[EditablePath, Depends(require_path_editor)]
"""The path being edited; a route taking it is guarded by `require_path_editor`."""
