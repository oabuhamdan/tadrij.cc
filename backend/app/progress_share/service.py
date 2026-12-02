"""Progress-card rules (spec feature `progress-card`): turn a card on or off, and compute what
it shows. Level reached and percent are computed live from the learner's completions on every
read, so a card never shows a stale snapshot and an undo lowers it at once."""

import re
import secrets
from dataclasses import replace
from enum import StrEnum

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core import clock
from app.core.i18n import Localized
from app.fields.models import Field
from app.fields.schemas import FieldRef
from app.my_roadmap import service as my_roadmap
from app.my_roadmap import unlocking
from app.onboarding.schemas import Depth
from app.progress_share.models import TOKEN_LENGTH, TOKEN_PATTERN, ProgressCard
from app.progress_share.schemas import CardPath, PublicCard, ShareState
from app.roadmaps.models import Path

MAX_FIRST_NAME = 40
NO_NAME = "Learner"
_TOKEN = re.compile(TOKEN_PATTERN)
_NAME_PREFIXES = frozenset({"عبد", "abd", "abdul", "abdel", "أبو", "abu"})
_DOMAIN = re.compile(r"\w\.[A-Za-z]{2,}")


class Refusal(StrEnum):
    """Why a card was not created; the router turns it into its HTTP error."""

    nothing_to_share = "nothing_to_share"


def new_token() -> str:
    """16 random bytes as URL-safe base64: 22 characters, unguessable."""
    return secrets.token_urlsafe(16)


def is_token(value: str) -> bool:
    """True for exactly 22 URL-safe characters (the pattern the database enforces)."""
    return len(value) == TOKEN_LENGTH and _TOKEN.fullmatch(value) is not None


def _is_contact_detail(word: str) -> bool:
    """True for a word that looks like an email, URL, domain, phone number or number."""
    if "@" in word or "://" in word or word.lower().startswith("www."):
        return True
    if _DOMAIN.search(word):
        return True
    return sum(char.isdigit() for char in word) >= 3 or not any(c.isalpha() for c in word)


def first_name(display_name: str) -> str:
    """The first whitespace-separated word of the display name that is not a contact detail
    (email, URL, domain, phone or digits), at most 40 characters; "Learner" when none.
    A compound Arabic name (Abd, Abu and the like) keeps its second word, and a name with an
    "@" word ("name @ x.com") shows nothing. Design decision: a card never shows a last name
    or anything contactable."""
    words = display_name.split()
    if any(word.startswith("@") for word in words):
        return NO_NAME
    for index, word in enumerate(words):
        if _is_contact_detail(word):
            continue
        following = words[index + 1 : index + 2]
        if word.lower() in _NAME_PREFIXES and following and not _is_contact_detail(following[0]):
            word = f"{word} {following[0]}"
        return word[:MAX_FIRST_NAME]
    return NO_NAME


def reached_depth(loaded: my_roadmap.Loaded) -> Depth | None:
    """The deepest level whose every counted level is completed, else None (design note
    `n_depth`: progress at each target, computed exactly, never from a rounded percent)."""
    for depth in reversed(list(Depth)):
        at_depth = replace(loaded.learner, target=depth.number)
        if unlocking.is_complete(loaded.graph, at_depth):
            return depth
    return None


def _percent(loaded: my_roadmap.Loaded) -> int:
    """Progress at the learner's saved target (Essentials when none)."""
    return unlocking.percent(loaded.graph, loaded.learner)


def _link(public_base_url: str, token: str) -> str:
    return f"{public_base_url}/p/{token}"


def _state(loaded: my_roadmap.Loaded, token: str | None, public_base_url: str) -> ShareState:
    return ShareState(
        enabled=token is not None,
        url=None if token is None else _link(public_base_url, token),
        reached_depth=reached_depth(loaded),
        percent=_percent(loaded),
    )


def _token_of(session: Session, account_id: int, path: Path) -> str | None:
    return session.scalars(
        select(ProgressCard.token).where(
            ProgressCard.account_id == account_id, ProgressCard.path_id == path.id
        )
    ).one_or_none()


def share_state(session: Session, account_id: int, path: Path, public_base_url: str) -> ShareState:
    """Whether the learner shares this path, the link, and the live level and percent."""
    loaded = my_roadmap.load(session, account_id, path)
    return _state(loaded, _token_of(session, account_id, path), public_base_url)


def enable(
    session: Session, account_id: int, path: Path, public_base_url: str
) -> tuple[ShareState, bool] | Refusal:
    """Turn the card on: `(state, created)`; an existing card keeps its token (`created` is
    False). Refused until the learner has completed one level on the path."""
    loaded = my_roadmap.load(session, account_id, path)
    if not any(loaded.learner.completed.values()):
        return Refusal.nothing_to_share
    token = session.scalars(
        insert(ProgressCard)
        .values(account_id=account_id, path_id=path.id, token=new_token(), created_at=clock.now())
        .on_conflict_do_nothing(index_elements=["account_id", "path_id"])
        .returning(ProgressCard.token)
    ).one_or_none()
    created = token is not None
    if token is None:
        token = _token_of(session, account_id, path)
    assert token is not None  # the unique (account, path) row exists after the upsert
    return _state(loaded, token, public_base_url), created


def revoke(session: Session, account_id: int, path_slug: str) -> None:
    """Turn the card off by deleting it (also when there is none, and for a path that has since
    gone draft, so a learner can always switch sharing off). The old token is gone for good."""
    session.execute(
        delete(ProgressCard).where(
            ProgressCard.account_id == account_id,
            ProgressCard.path_id.in_(select(Path.id).where(Path.slug == path_slug)),
        )
    )


def public_card(session: Session, token: str) -> PublicCard | None:
    """The card behind a token, or None for a malformed or unknown token and for a path that is
    no longer live (the row stays, the card is hidden). Shows only first name, path, field,
    level and percent."""
    if not is_token(token):
        return None
    row = session.execute(
        select(ProgressCard.account_id, Account.display_name, Path, Field)
        .join(Account, Account.id == ProgressCard.account_id)
        .join(Path, Path.id == ProgressCard.path_id)
        .join(Field, Field.id == Path.field_id)
        .where(ProgressCard.token == token, Path.status == "live")
    ).one_or_none()
    if row is None:
        return None
    account_id, display_name, path, field = row
    loaded = my_roadmap.load(session, account_id, path)
    return PublicCard(
        first_name=first_name(display_name),
        path=CardPath(slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)),
        field=FieldRef(slug=field.slug, name=Localized(ar=field.name_ar, en=field.name_en)),
        reached_depth=reached_depth(loaded),
        percent=_percent(loaded),
    )
