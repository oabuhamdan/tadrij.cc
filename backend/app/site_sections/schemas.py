"""Request and response shapes of the section endpoints (no email, no account id)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.site_sections.keys import SectionKey


class PublicSection(BaseModel):
    """One section as visitors see it: its effective visibility only."""

    key: SectionKey
    visible: bool


class PublicSections(BaseModel):
    """All seven sections plus the visible menu keys in order."""

    items: list[PublicSection]
    nav: list[SectionKey]


class AdminSection(BaseModel):
    """One section as the admin page shows it."""

    key: SectionKey
    visible: bool
    effective: bool
    locked: bool
    in_menu: bool
    requires: SectionKey | None
    position: int
    updated_at: datetime
    updated_by: str | None


class AdminSections(BaseModel):
    """The admin list: menu keys by position, then `community`."""

    items: list[AdminSection]


class VisibleForm(BaseModel):
    """Body of `PUT /api/admin/site-sections/{key}`."""

    model_config = ConfigDict(extra="forbid")

    visible: bool
