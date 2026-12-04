"""Response shapes of the shell endpoints; `Panel` is shared with item 3 (accounts)."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.i18n import Localized


class Panel(StrEnum):
    """A panel a person may open (design note `s_panels`), in the order menus list them."""

    student = "student"
    owner = "owner"
    admin = "admin"


class BrandInfo(BaseModel):
    """The brand in both languages and the glyph of the icon (settings `BRAND_*`)."""

    model_config = ConfigDict(extra="forbid")

    name: Localized
    tagline: Localized
    mark: str


class SiteInfo(BaseModel):
    """What the public may know about the deployment: contact, brand, origin and legal state."""

    model_config = ConfigDict(extra="forbid")

    contact_email: str
    brand: BrandInfo
    public_base_url: str
    legal_reviewed: bool
    google_sign_in: bool  # true when the Google client keys are set (ADR 0016)
    ga_measurement_id: str  # empty when analytics is off; the frontend loads Google only if set


class Viewer(BaseModel):
    """The signed-in person as the shell shows them: never an email, id or role internals."""

    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=1, max_length=80)
    panels: list[Panel]
    email_verified: bool  # soft policy: unverified accounts keep full access (ADR 0016)

    @field_validator("panels")
    @classmethod
    def _unique_in_menu_order(cls, value: list[Panel]) -> list[Panel]:
        """Each panel once, in the order student, owner, admin, however the caller listed them."""
        return [panel for panel in Panel if panel in value]


class ViewerOut(BaseModel):
    """`viewer` is null for anyone not signed in."""

    model_config = ConfigDict(extra="forbid")

    viewer: Viewer | None
