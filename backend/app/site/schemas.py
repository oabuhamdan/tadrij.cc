"""Response shapes of the shell endpoints; `Panel` is shared with item 3 (accounts)."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Panel(StrEnum):
    """A panel a person may open (design note `s_panels`), in the order menus list them."""

    student = "student"
    owner = "owner"
    admin = "admin"


class SiteInfo(BaseModel):
    """What the public may know about the deployment (the footer's "Write to us")."""

    model_config = ConfigDict(extra="forbid")

    contact_email: str


class Viewer(BaseModel):
    """The signed-in person as the shell shows them: never an email, id or role internals."""

    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=1, max_length=80)
    panels: list[Panel]

    @field_validator("panels")
    @classmethod
    def _unique_in_menu_order(cls, value: list[Panel]) -> list[Panel]:
        """Each panel once, in the order student, owner, admin, however the caller listed them."""
        return [panel for panel in Panel if panel in value]


class ViewerOut(BaseModel):
    """`viewer` is null for anyone not signed in."""

    model_config = ConfigDict(extra="forbid")

    viewer: Viewer | None
