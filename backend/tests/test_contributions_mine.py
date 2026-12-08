"""My contributions (feature `my-contributions`): the author's list, counts and resend."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions import router
from app.contributions.models import Contribution
from app.core import clock
from app.core.models import RateLimitCounter
from tests.conftest import AppFactory, with_csrf
from tests.test_contributions_community import (
    NOT_SIGNED_IN,
    _make,
    _signed_in,
    unlist_web_development_owner,
)
from tests.test_contributions_submit import BUCKETS
from tests.test_roadmaps import _count_statements

MINE = "/api/me/contributions"
CHANGES_TITLE = "فيديو: React Hooks في 15 دقيقة"


@pytest.fixture(autouse=True)
def fresh_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection: start and end each test empty."""
    _clear(engine)
    yield
    _clear(engine)


def _clear(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture
def nour(app_factory: AppFactory, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A browser signed in as Nour (four sample contributions), send limit lifted."""
    monkeypatch.setattr(router, "ACCOUNT_SENDS_PER_MINUTE", 1000)
    return _signed_in(app_factory, "nour@tadrij.example")


def _changes_id(client: TestClient) -> int:
    items = client.get(MINE).json()["items"]
    return int(next(i["id"] for i in items if i["title"] == CHANGES_TITLE))


def test_nour_sees_her_four_rows_newest_first_with_counts(nour: TestClient) -> None:
    body = nour.get(MINE).json()
    assert body["counts"] == {"all": 4, "in_review": 1, "accepted": 1, "changes_requested": 1}
    assert body["total"] == 4
    statuses = [i["status"] for i in body["items"]]
    assert statuses == ["in_review", "changes_requested", "accepted", "declined"]
    review, changes, accepted, declined = body["items"]
    assert review["note"] is None and review["can_resend"] is False
    assert changes["note"] and changes["can_resend"] is True
    assert accepted["note"] and declined["note"]
    assert {"topic", "path", "reason", "useful_count", "submitted_at"} <= review.keys()
    assert review["path"]["owner_name"] and set(review["path"]["owner_name"]) == {"ar", "en"}
    assert not {"account_id", "email", "hidden_at", "reviewed_by_account_id"} & review.keys()


def test_the_status_filter_and_boundaries(nour: TestClient, db_session: Session) -> None:
    _make(
        db_session,
        status="snoozed",
        decided_at=None,
        snoozed_until=clock.now(),
        url="https://example.org/snz",
    )
    snoozed_group = nour.get(f"{MINE}?status=in_review").json()
    assert {i["status"] for i in snoozed_group["items"]} == {"in_review", "snoozed"}
    assert snoozed_group["total"] == 2
    assert snoozed_group["counts"]["all"] == 5  # counts ignore the filter
    accepted = nour.get(f"{MINE}?status=accepted").json()
    assert [i["status"] for i in accepted["items"]] == ["accepted"]
    changes = nour.get(f"{MINE}?status=changes_requested").json()
    assert len(changes["items"]) == 1
    for bad in ("?status=declined", "?status=", "?limit=0", "?limit=101", "?offset=-1"):
        assert nour.get(f"{MINE}{bad}").status_code == 422, bad
    page = nour.get(f"{MINE}?limit=2&offset=3").json()
    assert (len(page["items"]), page["total"]) == (2, 5)


def test_hidden_rows_are_still_listed_to_their_author(
    nour: TestClient, db_session: Session
) -> None:
    row = _make(db_session, url="https://example.org/hid", hidden_at=clock.now())
    items = nour.get(MINE).json()["items"]
    assert next(i for i in items if i["id"] == row.id)["status"] == "accepted"
    assert "hidden_at" not in items[0]


def test_another_account_sees_none_of_nours_rows_and_signed_out_is_refused(
    app_factory: AppFactory, client: TestClient
) -> None:
    muna = _signed_in(app_factory, "muna@tadrij.example")
    assert muna.get(MINE).json()["counts"]["all"] == 1
    assert all(i["title"] != CHANGES_TITLE for i in muna.get(MINE).json()["items"])
    response = client.get(MINE)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_the_statement_count_does_not_grow_with_the_rows(
    nour: TestClient, db_session: Session, engine: Engine
) -> None:
    with _count_statements(engine) as few:
        assert nour.get(MINE).status_code == 200
    for n in range(16):
        _make(db_session, url=f"https://example.org/n-{n}")
    with _count_statements(engine) as many:
        assert len(nour.get(f"{MINE}?limit=50").json()["items"]) == 20
    assert len(many) == len(few)


def _resend(client: TestClient, contribution_id: int, body: Any = None) -> Any:
    url = f"{MINE}/{contribution_id}/resend"
    return client.post(url) if body is None else client.post(url, json=body)


def test_an_empty_resend_moves_the_row_to_in_review(nour: TestClient, db_session: Session) -> None:
    contribution_id = _changes_id(nour)
    response = _resend(nour, contribution_id)
    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["note"], body["decided_at"]) == ("in_review", None, None)
    assert body["resubmitted_at"] is not None and body["can_resend"] is False
    row = db_session.scalars(select(Contribution).where(Contribution.id == contribution_id)).one()
    db_session.refresh(row)
    assert (row.reviewer_note, row.decided_at) == (None, None)
    assert nour.get(MINE).json()["counts"] == {
        "all": 4,
        "in_review": 2,
        "accepted": 1,
        "changes_requested": 0,
    }


def test_a_resend_stores_edited_fields_under_the_submit_rules(
    nour: TestClient, db_session: Session
) -> None:
    contribution_id = _changes_id(nour)
    for bad in (
        {"title": "ab"},
        {"reason": "x" * 301},
        {"url": "http://example.org/x"},
        {"kind": "cheatsheet"},
        {"depth": 2},
    ):
        assert _resend(nour, contribution_id, bad).status_code == 422, bad
    clash = db_session.scalars(
        select(Contribution.url)
        .join(Account, Account.id == Contribution.account_id)
        .where(
            Account.email == "omar@tadrij.example", Contribution.status == "accepted"
        )  # accepted, react level 1 like Nour's
    ).one()
    refused = _resend(nour, contribution_id, {"url": clash})
    assert (refused.status_code, refused.json()["code"]) == (409, "duplicate_contribution")
    ok = _resend(nour, contribution_id, {"title": "  New   title ", "kind": "article"})
    assert ok.status_code == 200
    assert (ok.json()["title"], ok.json()["kind"]) == ("New title", "article")


def test_a_resend_may_keep_its_own_link(nour: TestClient) -> None:
    contribution_id = _changes_id(nour)
    url = next(i["url"] for i in nour.get(MINE).json()["items"] if i["id"] == contribution_id)
    assert _resend(nour, contribution_id, {"url": url}).status_code == 200


def test_only_changes_requested_rows_can_be_resent(nour: TestClient) -> None:
    for item in nour.get(MINE).json()["items"]:
        if item["status"] == "changes_requested":
            continue
        refused = _resend(nour, item["id"])
        assert (refused.status_code, refused.json()["code"]) == (409, "not_editable")
    contribution_id = _changes_id(nour)
    assert _resend(nour, contribution_id).status_code == 200
    again = _resend(nour, contribution_id)
    assert (again.status_code, again.json()["code"]) == (409, "not_editable")


def test_a_hidden_row_cannot_be_resent_but_stays_listed(
    nour: TestClient, db_session: Session
) -> None:
    contribution_id = _changes_id(nour)
    db_session.get(Contribution, contribution_id).hidden_at = clock.now()  # type: ignore[union-attr]
    db_session.flush()
    item = next(i for i in nour.get(MINE).json()["items"] if i["id"] == contribution_id)
    assert (item["status"], item["can_resend"]) == ("changes_requested", False)
    refused = _resend(nour, contribution_id, {"url": "https://example.org/new-link"})
    assert (refused.status_code, refused.json()["code"]) == (409, "not_editable")


def test_resend_of_another_accounts_or_unknown_row_is_404(
    nour: TestClient, app_factory: AppFactory
) -> None:
    contribution_id = _changes_id(nour)
    muna = _signed_in(app_factory, "muna@tadrij.example")
    for target in (contribution_id, 999999):
        response = _resend(muna, target)
        assert (response.status_code, response.json()["code"]) == (404, "contribution_not_found")
    assert nour.get(MINE).json()["counts"]["changes_requested"] == 1


def test_resend_needs_a_session_and_csrf(client: TestClient, nour: TestClient) -> None:
    contribution_id = _changes_id(nour)
    signed_out = with_csrf(client).post(f"{MINE}/{contribution_id}/resend")
    assert (signed_out.status_code, signed_out.json()) == (401, NOT_SIGNED_IN)
    nour.headers.pop("x-csrf-token", None)
    refused = _resend(nour, contribution_id)
    assert (refused.status_code, refused.json()["code"]) == (403, "csrf_failed")


def test_resend_shares_the_send_rate_limit(app_factory: AppFactory) -> None:
    nour = _signed_in(app_factory, "nour@tadrij.example")
    codes = [_resend(nour, 999999).status_code for _ in range(6)]
    assert codes == [404] * 5 + [429]


def test_an_unlisted_owner_is_not_named_on_my_contributions(
    nour: TestClient, db_session: Session
) -> None:
    unlist_web_development_owner(db_session)
    items = nour.get(MINE).json()["items"]
    web = [i for i in items if i["path"]["slug"] == "web-development"]
    assert web
    assert all(i["path"]["owner_name"] is None for i in web)
