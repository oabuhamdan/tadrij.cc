"""Request and response shapes of the AI path creation switch (display name only, no email)."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.ai_paths.audit import Outcome, PathStatus, Tool
from app.ai_paths.models import Scope
from app.ai_paths.scope_rules import ALL_NEEDS_EDIT_OR_PUBLISH, DEFAULT_SCOPES, issue_problem
from app.core.i18n import Localized


class SettingOut(BaseModel):
    """The switch, who last changed it, and the addresses a model's client needs."""

    enabled: bool
    updated_at: datetime
    updated_by: str | None
    mcp_url: str
    api_url: str


class SettingForm(BaseModel):
    """Body of `PUT /api/admin/ai-paths/setting`."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool


class TokenIssueForm(BaseModel):
    """Body of `POST /api/admin/ai-paths/tokens`: a one-line label, a lifetime in days and the
    scopes (1 to 4 distinct; omitted means create only, so item 28's clients keep working)."""

    model_config = ConfigDict(extra="forbid")

    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    expires_in_days: Annotated[int, Field(ge=1, le=90)]
    scopes: list[Scope] = Field(default_factory=lambda: list(DEFAULT_SCOPES))

    @field_validator("scopes", mode="before")
    @classmethod
    def _shape(cls, value: object) -> object:
        """Empty, unknown or repeated scopes are one `fields.scopes` error (not one per item).
        The `paths:all` rule is the service's, which names its own reason."""
        if isinstance(value, list) and issue_problem(value) not in (
            None,
            ALL_NEEDS_EDIT_OR_PUBLISH,
        ):
            raise ValueError("scopes")
        return value

    @field_validator("label")
    @classmethod
    def _one_line(cls, value: str) -> str:
        """A label is shown in lists and logs: no line breaks or control characters."""
        if any((char.isspace() and char != " ") or not char.isprintable() for char in value):
            raise ValueError("one_line")
        return value


class TokenRow(BaseModel):
    """A token as the admin list shows it: the prefix only, never the secret or its hash."""

    id: int
    label: str
    prefix: str
    scopes: list[Scope]
    status: Literal["active", "expired", "revoked"]
    created_at: datetime
    expires_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None
    issued_by: str


class IssuedToken(BaseModel):
    """The one response that ever carries the secret."""

    token: TokenRow
    secret: str


class AiFieldRow(BaseModel):
    """A field a model may name when creating a path."""

    slug: str
    name: Localized


class CallToken(BaseModel):
    """The token a call used, by label (the label survives a revoke; the secret never shows)."""

    id: int
    label: str
    scopes: list[Scope]


class CallPath(BaseModel):
    """The path a call touched, when it still exists."""

    slug: str
    title: Localized


class CallRow(BaseModel):
    """One audited model call: what, when and with which token. Ids and words only."""

    id: int
    created_at: datetime
    tool: Tool
    outcome: Outcome
    token: CallToken | None
    path: CallPath | None
    status_before: PathStatus | None
    status_after: PathStatus | None
    target: str | None
