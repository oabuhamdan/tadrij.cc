"""Request and response shapes of the AI path creation switch (display name only, no email)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class SettingOut(BaseModel):
    """The switch, who last changed it, and the addresses a model's client needs."""

    enabled: bool
    updated_at: datetime
    updated_by: str | None
    mcp_url: str
    api_url: str
    scope: Literal["paths:create"]


class SettingForm(BaseModel):
    """Body of `PUT /api/admin/ai-paths/setting`."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
