"""Section rules: effective visibility, menu order and the admin switch (ADR 0015).

Nothing is cached in the process: every call reads the eight-row table, so a change applies on
the next request in every API worker.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core import clock
from app.core.errors import ApiError
from app.site_sections.keys import DEFAULT_POSITIONS, LOCKED, MENU_KEYS, REQUIRES, SectionKey
from app.site_sections.models import SiteSection
from app.site_sections.schemas import AdminSection, PublicSection, PublicSections

logger = logging.getLogger("tadrij.admin")


def _rows(session: Session) -> dict[SectionKey, SiteSection]:
    """Every stored row by key (the table has eight rows)."""
    rows = session.scalars(select(SiteSection)).all()
    return {SectionKey(row.key): row for row in rows}


def _effective(rows: dict[SectionKey, SiteSection]) -> dict[SectionKey, bool]:
    """Effective visibility per key: own flag and the flag of the required section.

    A missing row counts as visible; Roadmaps is always visible.
    """
    own = {key: key in LOCKED or key not in rows or rows[key].visible for key in SectionKey}
    return {key: own[key] and own[REQUIRES.get(key, key)] for key in SectionKey}


def hidden_sections(session: Session) -> frozenset[SectionKey]:
    """The sections the public cannot see, in one query; never contains `roadmaps`."""
    effective = _effective(_rows(session))
    return frozenset(key for key, shown in effective.items() if not shown)


def _menu_by_position(rows: dict[SectionKey, SiteSection]) -> list[SectionKey]:
    def position(key: SectionKey) -> int:
        return rows[key].position if key in rows else DEFAULT_POSITIONS[key]

    return sorted(MENU_KEYS, key=position)


def public_view(session: Session) -> PublicSections:
    """What `GET /api/site/sections` returns: effective visibility and the menu."""
    rows = _rows(session)
    effective = _effective(rows)
    return PublicSections(
        items=[PublicSection(key=key, visible=effective[key]) for key in SectionKey],
        nav=[key for key in _menu_by_position(rows) if effective[key]],
    )


def _actor_names(session: Session, rows: dict[SectionKey, SiteSection]) -> dict[int, str]:
    ids = {row.updated_by_account_id for row in rows.values() if row.updated_by_account_id}
    if not ids:
        return {}
    statement = select(Account.id, Account.display_name).where(Account.id.in_(ids))
    return {account_id: name for account_id, name in session.execute(statement)}


def _admin_row(
    key: SectionKey,
    rows: dict[SectionKey, SiteSection],
    effective: dict[SectionKey, bool],
    names: dict[int, str],
) -> AdminSection:
    row = rows[key]
    actor = row.updated_by_account_id
    return AdminSection(
        key=key,
        visible=row.visible,
        effective=effective[key],
        locked=key in LOCKED,
        in_menu=key in MENU_KEYS,
        requires=REQUIRES.get(key),
        position=row.position,
        updated_at=row.updated_at,
        updated_by=names.get(actor) if actor else None,
    )


def admin_list(session: Session) -> list[AdminSection]:
    """The admin list: menu keys by position, then `community`."""
    rows = _rows(session)
    effective = _effective(rows)
    names = _actor_names(session, rows)
    order = [*_menu_by_position(rows), SectionKey.community]
    return [_admin_row(key, rows, effective, names) for key in order if key in rows]


def _unknown(key: str) -> SectionKey:
    try:
        return SectionKey(key)
    except ValueError:
        raise ApiError(404, "section_not_found", "Section not found.") from None


def set_visible(session: Session, key: str, visible: bool, actor_id: int) -> AdminSection:
    """Switch one section; 404 for an unknown key, 409 for Roadmaps, no-op (no log) if unchanged.

    Returns the changed row.
    """
    section = _unknown(key)
    if section in LOCKED:
        raise ApiError(409, "section_locked", "This section is always visible.")
    row = session.scalar(select(SiteSection).where(SiteSection.key == section).with_for_update())
    if row is None:
        raise ApiError(404, "section_not_found", "Section not found.")
    if row.visible != visible:
        row.visible = visible
        row.updated_at = clock.now()
        row.updated_by_account_id = actor_id
        session.flush()
        logger.info(
            "admin.site_section_changed section=%s visible=%s actor=%s",
            section.value,
            str(visible).lower(),
            actor_id,
        )
    return next(item for item in admin_list(session) if item.key == section)
