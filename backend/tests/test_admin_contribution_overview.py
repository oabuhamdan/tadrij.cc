"""Review speed cards and the all-contributions table (spec feature 3 `contribution-overview`)."""

from collections.abc import Iterator
from datetime import timedelta
from itertools import count
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, delete, event, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution
from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf

CARDS = "/api/admin/contributions/paths"
TABLE = "/api/admin/contributions"
WEB = "web-development"
_url_numbers = count(1)  # every added row gets its own url (uq_contributions_open_url)


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))
    yield None


def _signed_in(app_factory: AppFactory, who: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": f"{who}@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    return _signed_in(app_factory, "muna")


def _card(client: TestClient, slug: str = WEB) -> dict[str, Any]:
    body = client.get(f"{CARDS}?limit=50").json()
    return next(card for card in body["items"] if card["slug"] == slug)


def _add(db: Session, status: str, **fields: Any) -> Contribution:
    """A contribution on the first topic of web-development by the first account."""
    topic_id = db.scalars(
        select(Topic.id).join(Path).where(Path.slug == WEB).order_by(Topic.id)
    ).first()
    account_id = db.scalars(select(Account.id).order_by(Account.id)).first()
    now = clock.now()
    decided = status in ("accepted", "declined", "duplicate", "changes_requested")
    row = Contribution(
        account_id=account_id,
        topic_id=topic_id,
        depth=1,
        kind="article",
        title=f"Added {status} {len(fields)}",
        url=f"https://example.org/added/{status}/{next(_url_numbers)}",
        reason="added by a test",
        status=status,
        reviewer_note="note" if status in ("declined", "changes_requested") else None,
        submitted_at=fields.pop("submitted_at", now),
        decided_at=fields.pop("decided_at", now if decided else None),
        snoozed_until=now + timedelta(days=7) if status == "snoozed" else None,
        **fields,
    )
    db.add(row)
    db.flush()
    return row


def test_the_card_of_web_development_matches_the_seed(admin: TestClient) -> None:
    body = admin.get(CARDS).json()
    assert body["items"][0]["slug"] == WEB
    assert _card(admin) == {
        "slug": WEB,
        "title": {"ar": "تطوير الويب", "en": "Web Development"},
        "owner": {"name": {"ar": "ليلى حدّاد", "en": "Layla Haddad"}},
        "accepted": 7,
        "pending": 5,
        "avg_review_days": 1.0,
        "acceptance_percent": 88,
        "waiting_over_5_days": 0,
    }


def test_a_path_with_nothing_decided_has_no_average_or_percent(
    admin: TestClient, db_session: Session
) -> None:
    db_session.execute(update(Contribution).values(hidden_at=clock.now()))
    card = _card(admin)
    assert card["accepted"] == 0
    assert card["avg_review_days"] is None
    assert card["acceptance_percent"] is None


def test_waiting_counts_in_review_rows_older_than_five_days(
    admin: TestClient, db_session: Session
) -> None:
    now = clock.now()
    before = _card(admin)["waiting_over_5_days"]
    _add(db_session, "in_review", submitted_at=now - timedelta(days=5))
    assert _card(admin)["waiting_over_5_days"] == before
    _add(db_session, "in_review", submitted_at=now - timedelta(days=5, seconds=1))
    assert _card(admin)["waiting_over_5_days"] == before + 1


def test_a_resubmitted_row_waits_from_its_resubmission(
    admin: TestClient, db_session: Session
) -> None:
    now = clock.now()
    before = _card(admin)["waiting_over_5_days"]
    _add(
        db_session,
        "in_review",
        submitted_at=now - timedelta(days=30),
        resubmitted_at=now - timedelta(days=1),
    )
    assert _card(admin)["waiting_over_5_days"] == before
    _add(
        db_session,
        "in_review",
        submitted_at=now - timedelta(days=1),
        resubmitted_at=now - timedelta(days=6),
    )
    assert _card(admin)["waiting_over_5_days"] == before + 1


def test_snoozed_is_pending_but_not_waiting(admin: TestClient, db_session: Session) -> None:
    before = _card(admin)
    _add(db_session, "snoozed", submitted_at=clock.now() - timedelta(days=20))
    after = _card(admin)
    assert after["pending"] == before["pending"] + 1
    assert after["waiting_over_5_days"] == before["waiting_over_5_days"]


def test_hidden_rows_count_in_no_card_number(admin: TestClient, db_session: Session) -> None:
    before = _card(admin)
    now = clock.now()
    _add(db_session, "accepted", hidden_at=now)
    _add(db_session, "in_review", submitted_at=now - timedelta(days=9), hidden_at=now)
    assert _card(admin) == before


def test_acceptance_counts_declined_and_duplicate_but_not_changes_requested(
    admin: TestClient, db_session: Session
) -> None:
    db_session.execute(update(Contribution).values(hidden_at=clock.now()))
    _add(db_session, "accepted")
    _add(db_session, "declined")
    _add(db_session, "duplicate")
    _add(db_session, "changes_requested")
    card = _card(admin)
    assert card["accepted"] == 1
    assert card["acceptance_percent"] == 33  # 1 of 3 decided
    _add(db_session, "accepted")
    assert _card(admin)["acceptance_percent"] == 50  # 2 of 4


def test_acceptance_rounds_half_up_and_the_average_has_one_decimal(
    admin: TestClient, db_session: Session
) -> None:
    db_session.execute(update(Contribution).values(hidden_at=clock.now()))
    now = clock.now()
    submitted = {"submitted_at": now - timedelta(days=3), "decided_at": now}
    for status in ("accepted", "declined", "declined", "declined", "declined", "declined"):
        _add(db_session, status, **dict(submitted))
    _add(db_session, "accepted", **dict(submitted))
    card = _card(admin)
    assert card["avg_review_days"] == 3.0
    assert card["acceptance_percent"] == 29  # 2 of 7 = 28.57
    db_session.execute(update(Contribution).values(hidden_at=clock.now()))
    for status in ("accepted", "declined", "declined", "declined", "declined", "declined",
                   "declined", "declined"):  # fmt: skip
        _add(db_session, status, **dict(submitted))
    assert _card(admin)["acceptance_percent"] == 13  # 1 of 8 = 12.5 rounds up


def _rows(client: TestClient, query: str = "") -> list[dict[str, Any]]:
    response = client.get(f"{TABLE}?limit=100{query}")
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def test_the_table_lists_newest_first_without_private_fields(admin: TestClient) -> None:
    body = admin.get(TABLE).json()
    items = body["items"]
    assert body["total"] >= len(items) > 0
    dates = [item["date"] for item in items]
    assert dates == sorted(dates, reverse=True)
    assert set(items[0]) == {"id", "title", "author", "path", "topic", "state", "date"}
    assert set(items[0]["author"]) == {"name"}
    text = admin.get(f"{TABLE}?limit=100").text
    for leak in ("tadrij.example", "example.org", "reviewer_note", "reason", "url"):
        assert leak not in text


def test_each_status_filter_returns_exactly_its_rows(
    admin: TestClient, db_session: Session
) -> None:
    now = clock.now()
    _add(db_session, "snoozed")
    _add(db_session, "duplicate")
    _add(db_session, "accepted", hidden_at=now)
    everything = _rows(admin)
    expected = {
        "in_review": {"in_review"},
        "accepted": {"accepted"},
        "not_accepted": {"not_accepted"},
        "hidden": {"hidden"},
    }
    for status, states in expected.items():
        rows = _rows(admin, f"&status={status}")
        assert rows, status
        assert {row["state"] for row in rows} == states
        assert {row["id"] for row in rows} == {r["id"] for r in everything if r["state"] in states}
    assert "hidden" in {row["state"] for row in everything}
    stored = {
        c.id: c
        for c in db_session.scalars(select(Contribution).where(Contribution.hidden_at.is_(None)))
    }
    in_review = {row["id"] for row in _rows(admin, "&status=in_review")}
    assert {i for i, c in stored.items() if c.status in ("in_review", "snoozed")} == in_review
    not_accepted = {row["id"] for row in _rows(admin, "&status=not_accepted")}
    assert {i for i, c in stored.items() if c.status in ("declined", "duplicate")} == not_accepted


def test_a_hidden_row_shows_as_hidden_whatever_its_status(
    admin: TestClient, db_session: Session
) -> None:
    row = _add(db_session, "declined", hidden_at=clock.now())
    found = next(r for r in _rows(admin) if r["id"] == row.id)
    assert found["state"] == "hidden"
    assert row.id not in {r["id"] for r in _rows(admin, "&status=not_accepted")}


def test_the_path_filter_takes_a_slug_and_an_unknown_one_is_empty(admin: TestClient) -> None:
    assert {r["path"]["slug"] for r in _rows(admin, f"&path={WEB}")} == {WEB}
    body = admin.get(f"{TABLE}?path=no-such-path").json()
    assert body["items"] == [] and body["total"] == 0


@pytest.mark.parametrize(
    "query",
    [
        "?status=nope",
        "?limit=0",
        "?limit=101",
        "?offset=-1",
        "?offset=10001",
        "?path=Bad_Slug",
        "?path=" + "a" * 65,
        "?path=",
    ],
)
def test_bad_table_parameters_are_422(admin: TestClient, query: str) -> None:
    assert admin.get(f"{TABLE}{query}").status_code == 422


def test_bad_card_limits_are_422(admin: TestClient) -> None:
    for query in ("?limit=0", "?limit=101", "?offset=-1"):
        assert admin.get(f"{CARDS}{query}").status_code == 422


def _statements(engine: Engine | Connection, client: TestClient, url: str) -> int:
    seen: list[str] = []

    def record(_c: object, _cur: object, statement: str, *_rest: object) -> None:
        if "SAVEPOINT" not in statement:  # the test harness's own savepoint bookkeeping
            seen.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        assert client.get(url).status_code == 200
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return len(seen)


def test_query_counts_do_not_grow_with_rows(admin: TestClient, db_session: Session) -> None:
    engine = db_session.get_bind()
    urls = (CARDS, f"{TABLE}?limit=100")
    for url in urls:
        _statements(engine, admin, url)  # warm: the first call also loads the session
    before = {url: _statements(engine, admin, url) for url in urls}
    for _ in range(5):
        _add(db_session, "accepted")
        _add(db_session, "in_review")
    after = {url: _statements(engine, admin, url) for url in urls}
    assert after == before


def test_every_route_needs_an_admin(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    student = _signed_in(app_factory, "ahmad")
    owner = _signed_in(app_factory, "layla")
    for url in (CARDS, TABLE):
        assert visitor.get(url).json()["code"] == "not_signed_in", url
        for who in (student, owner):
            response = who.get(url)
            assert response.status_code == 403 and response.json()["code"] == "forbidden", url
