"""Request and response shapes of the owner live-sessions API (O05)."""

import re
from datetime import date as Date
from datetime import datetime
from datetime import time as Time
from typing import Annotated, Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.i18n import Localized
from app.live.states import Status

OwnerLivePlatform = Literal["zoom", "teams"]
OwnerLiveLevel = Literal["essentials", "practitioner", "mastery"]

MAX_TITLE_LENGTH = 120
MAX_URL_LENGTH = 2048
# Longer input is still answered with 422 `invalid_url` (not `validation_error`) up to this cap.
MAX_RECORDING_INPUT_LENGTH = 4096
_CLOCK_TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
_SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"

_Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TITLE_LENGTH)
]
_TopicSlug = Annotated[str, Field(max_length=64, pattern=_SLUG)]
_Duration = Annotated[int, Field(ge=5, le=480)]
_JoinUrl = Annotated[str, Field(max_length=MAX_URL_LENGTH)]


def _parse_clock_time(value: Any) -> Any:
    """Accept only `HH:MM` text for the time of day (no seconds, no offset)."""
    if isinstance(value, str) and not _CLOCK_TIME.fullmatch(value):
        raise ValueError("time must be HH:MM")
    return value


class OwnerLiveScheduleBody(BaseModel):
    """What the owner sends to schedule a session; the date and time are in the platform zone."""

    model_config = ConfigDict(extra="forbid")

    title: _Title
    topic: _TopicSlug | None = None
    level: OwnerLiveLevel | None = None
    date: Date
    time: Time
    duration_minutes: _Duration
    platform: OwnerLivePlatform
    join_url: _JoinUrl

    _clock_time = field_validator("time", mode="before")(_parse_clock_time)


class OwnerLiveChangeBody(BaseModel):
    """A partial edit: only the fields sent change; `topic: null` also clears the level."""

    model_config = ConfigDict(extra="forbid")

    title: _Title | None = None
    topic: _TopicSlug | None = None
    level: OwnerLiveLevel | None = None
    date: Date | None = None
    time: Time | None = None
    duration_minutes: _Duration | None = None
    platform: OwnerLivePlatform | None = None
    join_url: _JoinUrl | None = None

    _clock_time = field_validator("time", mode="before")(_parse_clock_time)

    @model_validator(mode="after")
    def _only_known_nulls(self) -> Self:
        """At least one field is sent, and only `topic` and `level` may be null."""
        sent = self.model_fields_set
        if not sent:
            raise ValueError("send at least one field")
        required = sent - {"topic", "level"}
        if any(getattr(self, name) is None for name in required):
            raise ValueError("this field cannot be null")
        return self


class OwnerLiveRecordingBody(BaseModel):
    """The recording link of an ended session."""

    model_config = ConfigDict(extra="forbid")

    recording_url: Annotated[str, Field(max_length=MAX_RECORDING_INPUT_LENGTH)]


class OwnerLiveTopicRef(BaseModel):
    """A topic by slug and title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class OwnerLiveTopicOption(OwnerLiveTopicRef):
    """A topic of the path with the levels written for it."""

    levels: list[OwnerLiveLevel]


class OwnerLiveOptions(BaseModel):
    """The topic and level choices of the schedule form, in route order."""

    model_config = ConfigDict(extra="forbid")

    topics: list[OwnerLiveTopicOption]


class OwnerLiveSession(BaseModel):
    """A session as its owner sees it, with the private join link and the registrations count."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    starts_at: datetime
    ends_at: datetime
    date: Date
    time: str
    duration_minutes: int
    platform: OwnerLivePlatform
    join_url: str
    status: Status
    registrations: int
    has_recording: bool
    recording_url: str | None
    topic: OwnerLiveTopicRef | None
    level: OwnerLiveLevel | None
