"""Shapes of the admin paths routes: no email, account id or hash of any owner."""

from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.admin_paths.go_live import GoLive
from app.contributions.text import clean_text
from app.core.i18n import Localized
from app.core.media import CoverUrl
from app.core.schema_limits import model_shown_limits
from app.fields.schemas import FieldRef

MAX_TITLE = 120
MAX_SUMMARY = 400
MAX_FIELD_SLUG = 64
RAW_TEXT_LIMIT = 2000  # bounds the work on a hostile body before the real limit applies
FIRST_REVIEW_DATE = date(2020, 1, 1)

PathStatus = Literal["draft", "coming_soon", "live"]
PathAudience = Literal["beginner", "intermediate", "advanced"]


class AdminPathTrainerOption(BaseModel):
    """A trainer profile an admin may name as owner or backup owner."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized
    has_account: bool


class AdminPathHours(BaseModel):
    """Estimated hours per depth; sent by the admin, so the order is checked by the service."""

    model_config = ConfigDict(extra="forbid")

    essentials: int = Field(ge=-100_000, le=100_000)
    practitioner: int = Field(ge=-100_000, le=100_000)
    mastery: int = Field(ge=-100_000, le=100_000)


class AdminPathRow(BaseModel):
    """One path in the admin list: who runs it, when it was reviewed, how many people use it."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    status: PathStatus
    field: FieldRef
    cover_url: str | None
    owner: AdminPathTrainerOption | None
    backup_owner: AdminPathTrainerOption | None
    audience: PathAudience | None
    hours: AdminPathHours | None
    last_reviewed_on: date | None
    review_overdue: bool
    review_overdue_days: int | None
    students: int
    topics: int
    go_live: GoLive


class AdminPathText(BaseModel):
    """A text in both languages, cleaned and limited per language."""

    model_config = ConfigDict(extra="forbid")

    ar: str = Field(max_length=RAW_TEXT_LIMIT)
    en: str = Field(max_length=RAW_TEXT_LIMIT)


class AdminPathTitle(AdminPathText):
    """The path title: 1 to 120 characters per language."""

    model_config = ConfigDict(extra="forbid", json_schema_extra=model_shown_limits(1, MAX_TITLE))

    @field_validator("ar", "en")
    @classmethod
    def _clean(cls, value: str) -> str:
        return clean_text(value, 1, MAX_TITLE, one_line=True)


class AdminPathSummary(AdminPathText):
    """The path summary: 1 to 400 characters per language."""

    model_config = ConfigDict(extra="forbid", json_schema_extra=model_shown_limits(1, MAX_SUMMARY))

    @field_validator("ar", "en")
    @classmethod
    def _clean(cls, value: str) -> str:
        return clean_text(value, 1, MAX_SUMMARY, one_line=False)


class AdminPathCreateForm(BaseModel):
    """What an admin sends to start a draft path."""

    model_config = ConfigDict(extra="forbid")

    title: AdminPathTitle
    summary: AdminPathSummary
    field: str = Field(max_length=MAX_FIELD_SLUG)
    cover_url: CoverUrl | None = None


class AdminPathUpdateForm(BaseModel):
    """Fields of a path an admin may change; at least one, sent ones only."""

    model_config = ConfigDict(extra="forbid")

    owner: str | None = Field(default=None, max_length=64)
    backup_owner: str | None = Field(default=None, max_length=64)
    status: PathStatus | None = None
    audience: PathAudience | None = None
    hours: AdminPathHours | None = None
    reviewed_on: date | None = None
    field: str | None = Field(default=None, max_length=MAX_FIELD_SLUG)
    cover_url: CoverUrl | None = None
    title: AdminPathTitle | None = None
    summary: AdminPathSummary | None = None

    @model_validator(mode="after")
    def _something_to_change(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("send at least one field")
        required = ("status", "audience", "hours", "reviewed_on", "field", "title", "summary")
        for name in required:
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self
