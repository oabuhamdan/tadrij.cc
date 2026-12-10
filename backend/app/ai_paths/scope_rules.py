"""Pure rules about the scopes a token holds (ADR 0018); no database, no HTTP."""

from collections.abc import Sequence
from typing import get_args

from app.ai_paths.models import TOKEN_SCOPES, Scope

ALL_NEEDS_EDIT_OR_PUBLISH = "all_needs_edit_or_publish"
DEFAULT_SCOPES: tuple[Scope, ...] = ("paths:create", "paths:edit", "paths:publish", "paths:all")


def scopes_of(values: Sequence[str]) -> frozenset[Scope]:
    """The known scopes among stored `values` (the database check keeps them all known)."""
    known: dict[str, Scope] = {name: name for name in get_args(Scope)}
    return frozenset(known[value] for value in values if value in known)


def issue_problem(values: Sequence[str]) -> str | None:
    """Why `values` cannot be a new token's scopes (a `fields.scopes` reason), or None.

    design note: ADR 0018 `paths:all` only widens reach, so it needs edit or publish.
    """
    if not values:
        return "required"
    if any(value not in TOKEN_SCOPES for value in values):
        return "unknown_scope"
    if len(set(values)) != len(values):
        return "duplicate"
    if "paths:all" in values and not {"paths:edit", "paths:publish"} & set(values):
        return ALL_NEEDS_EDIT_OR_PUBLISH
    return None
