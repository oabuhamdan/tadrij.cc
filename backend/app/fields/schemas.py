"""Shapes of the fields routes; the public rows carry no id, order or timestamp."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.contributions.text import clean_text
from app.core.i18n import Localized

MAX_NAME = 60
RAW_TEXT_LIMIT = 500  # bounds the work on a hostile body before the real limit applies
MAX_DISPLAY_ORDER = 1000


class FieldRef(BaseModel):
    """A field as a path or trainer card names it."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized


class FieldRow(FieldRef):
    """A field in the public list; `path_count` counts live and coming-soon paths."""

    path_count: int


class AdminFieldRow(FieldRow):
    """A field in the admin list, with what keeps it from being deleted."""

    display_order: int
    trainer_count: int
    draft_path_count: int


class FieldName(BaseModel):
    """The field name in both languages: one line of 1 to 60 characters each."""

    model_config = ConfigDict(extra="forbid")

    ar: str = Field(max_length=RAW_TEXT_LIMIT)
    en: str = Field(max_length=RAW_TEXT_LIMIT)

    @field_validator("ar", "en")
    @classmethod
    def _clean(cls, value: str) -> str:
        return clean_text(value, 1, MAX_NAME, one_line=True)


class FieldCreateForm(BaseModel):
    """What an admin sends to add a field."""

    model_config = ConfigDict(extra="forbid")

    name: FieldName


class FieldUpdateForm(BaseModel):
    """What an admin may change: the name, the position, or both; at least one."""

    model_config = ConfigDict(extra="forbid")

    name: FieldName | None = None
    display_order: int | None = Field(default=None, ge=0, le=MAX_DISPLAY_ORDER)

    @model_validator(mode="after")
    def _something_to_change(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("send at least one field")
        for sent in self.model_fields_set:
            if getattr(self, sent) is None:
                raise ValueError(f"{sent} cannot be empty")
        return self
