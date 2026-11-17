"""Tables owned by the shared core (no feature owns them)."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class RateLimitCounter(Base):
    """Hits of one client in one bucket during one app-clock minute (rate limit, spec feature 2).

    `client_key` is an HMAC of the client address with `SECRET_KEY`, never the raw address.
    """

    __tablename__ = "rate_limit_counter"
    __table_args__ = (
        CheckConstraint("hits >= 0", name="hits_non_negative"),
        Index(None, "window_start"),
    )

    bucket: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    hits: Mapped[int] = mapped_column(Integer, nullable=False)
