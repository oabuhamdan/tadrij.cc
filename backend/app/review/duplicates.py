"""Spotting a suggestion the topic already has (design O06 "resembles X accepted by Y")."""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution

_WHITESPACE_RUN = re.compile(r"\s+")


@dataclass(frozen=True)
class PossibleDuplicate:
    """The accepted contribution a waiting one resembles."""

    title: str
    author_name: str
    decided_at: datetime


def normal_url(url: str) -> str:
    """The link without scheme, `www.`, query, fragment or trailing slash; host in lower case."""
    parts = urlsplit(url.strip())
    host = (parts.hostname or "").removeprefix("www.")
    return f"{host}{parts.path.rstrip('/')}"


def normal_title(title: str) -> str:
    """The title after NFC, case folding and whitespace collapse."""
    return _WHITESPACE_RUN.sub(" ", unicodedata.normalize("NFC", title)).strip().casefold()


def possible_duplicates(
    session: Session, rows: Sequence[Contribution]
) -> dict[int, PossibleDuplicate]:
    """For each row (by id) the latest other accepted, not hidden row of its topic that has the
    same normalized link or title; rows without a match are absent. One query for all rows.
    """
    if not rows:
        return {}
    accepted = session.execute(
        select(Contribution, Account.display_name)
        .join(Account, Account.id == Contribution.account_id)
        .where(
            Contribution.topic_id.in_({row.topic_id for row in rows}),
            Contribution.status == "accepted",
            Contribution.hidden_at.is_(None),
        )
        .order_by(Contribution.decided_at.desc(), Contribution.id.desc())
    ).all()
    found: dict[int, PossibleDuplicate] = {}
    for row in rows:
        url, title = normal_url(row.url), normal_title(row.title)
        for other, author in accepted:
            same = normal_url(other.url) == url or normal_title(other.title) == title
            if other.topic_id == row.topic_id and other.id != row.id and same:
                found[row.id] = PossibleDuplicate(other.title, author, _decided(other))
                break
    return found


def _decided(contribution: Contribution) -> datetime:
    """The decision date of an accepted row (`decided_has_date` guarantees it)."""
    if contribution.decided_at is None:
        raise ValueError("an accepted contribution always has a decision date")
    return contribution.decided_at
