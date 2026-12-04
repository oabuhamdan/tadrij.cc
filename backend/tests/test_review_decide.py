"""Review decisions, feature `review-decide`: transitions, note rules and the undo window."""

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution
from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for
from tests.test_contributions_community import _make
from tests.test_path_editor_shell import sign_in  # noqa: F401
from tests.test_review_queue import QUEUE, SECRET_KEYS, _get, _waiting

SeedClient = Callable[[str | None], TestClient]
FORM = {"kind": "article", "depth": 1, "reason": "It explains it well."}


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


def _decide(client: TestClient, item_id: int, decision: str, note: str | None = None) -> Any:
    body: dict[str, Any] = {"decision": decision}
    if note is not None:
        body["note"] = note
    return client.post(f"{QUEUE}/{item_id}/decision", json=body)


def _undo(client: TestClient, item_id: int) -> Any:
    return client.post(f"{QUEUE}/{item_id}/undo")


def _row(db: Session, item_id: int) -> Contribution:
    db.expire_all()
    return db.scalars(select(Contribution).where(Contribution.id == item_id)).one()


def _ids(client: TestClient) -> list[int]:
    return [item["id"] for item in _waiting(client)]


def _age_decision(db: Session, item_id: int, seconds: int) -> None:
    """Move a decision (or a snooze) `seconds` into the past."""
    row = _row(db, item_id)
    shift = timedelta(seconds=seconds)
    values: dict[str, Any] = {}
    if row.decided_at is not None:
        values["decided_at"] = row.decided_at - shift
    if row.snoozed_until is not None:
        values["snoozed_until"] = row.snoozed_until - shift
    db.execute(update(Contribution).where(Contribution.id == item_id).values(**values))


def test_every_route_refuses_signed_out_students_other_owners_and_a_missing_csrf(
    sign_in: SeedClient,  # noqa: F811
    app_factory: AppFactory,
) -> None:
    item = _ids(sign_in("layla"))[0]
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        client = sign_in(who)
        assert _decide(client, item, "accept").status_code == status, who
        assert _undo(client, item).status_code == status, who
    assert sign_in("sara").post("/api/owner/paths/nope/review/1/decision").status_code == 403
    assert sign_in("muna").post("/api/owner/paths/nope/review/1/undo").status_code == 404
    bare = client_for(app_factory())
    bare.post(
        "/api/auth/sign-in",
        json={"email": "layla@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": bare.get("/api/csrf").json()["token"]},
    )
    assert bare.post(f"{QUEUE}/{item}/decision", json={"decision": "accept"}).status_code == 403
    assert bare.post(f"{QUEUE}/{item}/undo").status_code == 403
    assert _decide(sign_in("muna"), item, "accept").status_code == 200  # an admin may decide


def test_an_id_of_another_path_or_unknown_is_404_and_the_body_is_validated(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    foreign_topic = db_session.scalars(
        select(Topic.id).join(Path).where(Path.slug != "web-development")
    ).first()
    assert foreign_topic is not None
    foreign = _make(db_session, topic_id=foreign_topic, status="in_review", decided_at=None).id
    for missing in (foreign, 999_999):
        for call in (_decide(layla, missing, "accept"), _undo(layla, missing)):
            assert (call.status_code, call.json()["code"]) == (404, "contribution_not_found")
    item = _ids(layla)[0]
    assert _decide(layla, item, "merge").status_code == 422
    assert layla.post(f"{QUEUE}/{item}/decision", json={}).status_code == 422
    extra = layla.post(f"{QUEUE}/{item}/decision", json={"decision": "accept", "who": 1})
    assert extra.status_code == 422
    assert layla.post(f"{QUEUE}/0/decision", json={"decision": "accept"}).status_code == 422
    assert _row(db_session, item).status == "in_review"


@pytest.mark.parametrize(
    ("decision", "status", "note"),
    [
        ("accept", "accepted", "Great pick"),
        ("accept", "accepted", None),
        ("request_changes", "changes_requested", "Add a summary"),
        ("duplicate", "duplicate", "Already there"),
        ("duplicate", "duplicate", None),
        ("decline", "declined", "Off topic"),
    ],
)
def test_a_decision_writes_the_state_the_date_the_reviewer_and_the_note(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
    decision: str,
    status: str,
    note: str | None,
) -> None:
    layla = sign_in("layla")
    item = _ids(layla)[0]
    response = _decide(layla, item, decision, note)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["id"], body["status"], body["note"]) == (item, status, note)
    assert body["decided_at"] == clock.now().isoformat().replace("+00:00", "Z")
    assert body["snoozed_until"] is None and body["can_undo"] is True
    assert not SECRET_KEYS & body.keys()
    row = _row(db_session, item)
    layla_id = db_session.scalars(
        select(Account.id).where(Account.email == "layla@tadrij.example")
    ).one()
    assert (row.status, row.reviewer_note, row.reviewed_by_account_id) == (status, note, layla_id)
    assert row.decided_at == clock.now() and row.snoozed_until is None
    assert item not in _ids(layla)
    assert _get(layla)["counts"] == {"waiting": 4, "snoozed": 0, "done": 11}
    assert _get(layla)["decided_today"] == 1


def test_snooze_stores_a_week_and_no_note_and_comes_back_at_exactly_that_instant(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    item = _ids(layla)[0]
    response = _decide(layla, item, "snooze", "ignored")
    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["note"], body["decided_at"]) == ("snoozed", None, None)
    until = clock.now() + timedelta(days=7)
    assert body["snoozed_until"] == until.isoformat().replace("+00:00", "Z")
    assert body["can_undo"] is True
    assert _get(layla, "?tab=snoozed")["counts"] == {"waiting": 4, "snoozed": 1, "done": 10}
    assert _decide(layla, item, "accept").json()["code"] == "not_waiting"
    # one second before the end: still snoozed; at the end: waiting and decidable again
    other = _ids(layla)[0]
    assert _decide(layla, other, "snooze").status_code == 200
    _age_decision(db_session, other, 7 * 86400 - 1)
    assert other not in _ids(layla)
    assert _decide(layla, other, "accept").status_code == 409
    _age_decision(db_session, item, 7 * 86400)
    assert item in _ids(layla)
    assert _decide(layla, item, "accept", "Back again").status_code == 200
    row = _row(db_session, item)
    assert (row.status, row.snoozed_until) == ("accepted", None)


def test_the_note_rules(sign_in: SeedClient) -> None:  # noqa: F811
    layla = sign_in("layla")
    first, second, third, fourth, fifth = _ids(layla)
    for decision in ("request_changes", "decline"):
        for note in (None, "", "   "):
            refused = _decide(layla, first, decision, note)
            assert refused.status_code == 422, (decision, note)
            assert refused.json()["code"] == "note_required"
            assert "note" in refused.json()["fields"]
    assert _decide(layla, first, "accept", "").status_code == 200  # empty means absent
    assert _decide(layla, second, "decline", "x" * 500).json()["note"] == "x" * 500
    for bad in ("x" * 501, "bad\u202etext", "tab\x00null", "line\u2028sep"):
        refused = _decide(layla, third, "decline", bad)
        assert (refused.status_code, refused.json()["code"]) == (422, "validation_error"), bad
        assert "note" in refused.json()["fields"]
    assert _decide(layla, third, "decline", "x" * 5000).status_code == 422
    kept = _decide(layla, fourth, "request_changes", "  Cafe\u0301 first\r\nsecond  ")
    assert kept.json()["note"] == "Caf\u00e9 first\nsecond"  # NFC, trimmed, line break kept
    assert _decide(layla, fifth, "duplicate").json()["note"] is None


def test_a_row_that_is_not_waiting_is_409_and_a_double_click_decides_once(
    sign_in: SeedClient,  # noqa: F811
) -> None:
    layla = sign_in("layla")
    item = _ids(layla)[0]
    assert _decide(layla, item, "accept", "First").status_code == 200
    again = _decide(layla, item, "decline", "Second")
    assert (again.status_code, again.json()["code"]) == (409, "not_waiting")
    assert _decide(sign_in("muna"), item, "snooze").status_code == 409
    done = _get(layla, "?tab=done")["items"]
    assert next(i for i in done if i["id"] == item)["note"] == "First"


def _nours(layla: TestClient, nour: TestClient) -> dict[str, Any]:
    """Nour's waiting suggestion as the owner's queue shows it."""
    titles = {c["title"] for c in nour.get("/api/me/contributions").json()["items"]}
    return next(i for i in _waiting(layla) if i["title"] in titles)


def test_the_decision_reaches_the_public_card_and_the_author(
    sign_in: SeedClient,  # noqa: F811
) -> None:
    layla, nour = sign_in("layla"), sign_in("nour")
    item = _nours(layla, nour)
    assert _decide(layla, item["id"], "accept", "Welcome aboard").status_code == 200
    public = nour.get("/api/paths/web-development/contributions").json()["items"]
    card = next(c for c in public if c["title"] == item["title"])
    assert (card["note"], card["author_name"]) == ("Welcome aboard", item["author"]["name"])
    mine = next(
        c for c in nour.get("/api/me/contributions").json()["items"] if c["title"] == item["title"]
    )
    assert (mine["status"], mine["note"]) == ("accepted", "Welcome aboard")


def test_a_snoozed_row_still_shows_under_in_review_to_the_author(
    sign_in: SeedClient,  # noqa: F811
) -> None:
    layla, nour = sign_in("layla"), sign_in("nour")
    item = _nours(layla, nour)
    assert _decide(layla, item["id"], "snooze").status_code == 200
    in_review = nour.get("/api/me/contributions?status=in_review").json()["items"]
    mine = next(c for c in in_review if c["title"] == item["title"])
    assert (mine["status"], mine["note"]) == ("snoozed", None)


def test_a_decline_leaves_the_link_free_to_be_sent_again(
    sign_in: SeedClient,  # noqa: F811
) -> None:
    layla, nour = sign_in("layla"), sign_in("nour")
    item = _nours(layla, nour)
    assert _decide(layla, item["id"], "decline", "Not now").status_code == 200
    send = nour.post(
        f"/api/paths/web-development/topics/{item['topic']['slug']}/contributions",
        json={**FORM, "depth": item["depth"], "title": "Sent again", "url": item["url"]},
    )
    assert send.status_code == 201, send.text


def test_undo_restores_the_row_within_thirty_seconds_only(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    first, second, third = _ids(layla)[:3]
    assert _decide(layla, first, "decline", "Nope").json()["can_undo"] is True
    assert _decide(layla, second, "accept", "Yes").status_code == 200
    assert _decide(layla, third, "snooze").status_code == 200
    _age_decision(db_session, first, 30)  # exactly at the edge: allowed
    _age_decision(db_session, second, 31)  # one second late
    restored = _undo(layla, first)
    assert restored.status_code == 200, restored.text
    body = restored.json()
    assert (body["status"], body["note"], body["decided_at"]) == ("in_review", None, None)
    assert (body["snoozed_until"], body["can_undo"]) == (None, False)
    row = _row(db_session, first)
    assert (row.reviewer_note, row.decided_at, row.reviewed_by_account_id) == (None, None, None)
    late = _undo(layla, second)
    assert (late.status_code, late.json()["code"]) == (409, "not_undoable")
    assert _get(layla, "?tab=done")["items"][0]["can_undo"] is False  # window passed
    assert _undo(layla, third).status_code == 200  # a snooze undoes too
    assert _row(db_session, third).snoozed_until is None
    assert _undo(layla, third).status_code == 409  # nothing left to undo
    assert _undo(layla, first).status_code == 409


def test_undo_is_only_for_the_callers_own_unchanged_decision(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla, muna, nour = sign_in("layla"), sign_in("muna"), sign_in("nour")
    item = _nours(layla, nour)
    assert _decide(layla, item["id"], "request_changes", "Add detail").status_code == 200
    assert _undo(muna, item["id"]).status_code == 409  # not muna's decision
    flags = {i["id"]: i["can_undo"] for i in _get(muna, "?tab=done")["items"]}
    assert flags[item["id"]] is False
    # the author resends: the row is waiting again, nothing to undo
    resend = nour.post(f"/api/me/contributions/{item['id']}/resend")
    assert resend.status_code == 200, resend.text
    assert _undo(layla, item["id"]).status_code == 409
    # decided again by someone else: the first reviewer cannot undo it
    assert _decide(muna, item["id"], "accept").status_code == 200
    assert _undo(layla, item["id"]).status_code == 409
    assert _undo(muna, item["id"]).status_code == 200


def test_undoing_a_decline_is_refused_when_the_author_sent_the_link_again(
    sign_in: SeedClient,  # noqa: F811
) -> None:
    layla, nour = sign_in("layla"), sign_in("nour")
    item = _nours(layla, nour)
    assert _decide(layla, item["id"], "decline", "Not now").status_code == 200
    send = nour.post(
        f"/api/paths/web-development/topics/{item['topic']['slug']}/contributions",
        json={**FORM, "depth": item["depth"], "title": "Sent again", "url": item["url"]},
    )
    assert send.status_code == 201
    refused = _undo(layla, item["id"])
    assert (refused.status_code, refused.json()["code"]) == (409, "not_undoable")
