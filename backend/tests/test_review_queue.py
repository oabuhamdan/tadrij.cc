"""Review queue, feature `review-queue`: access, tabs, counts, track record, duplicates."""

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core import clock
from app.core.models import RateLimitCounter
from app.review.seed import seed
from app.roadmaps.models import Path, Topic
from tests.test_contributions_community import _make
from tests.test_path_editor_shell import sign_in  # noqa: F401

QUEUE = "/api/owner/paths/web-development/review"
SECRET_KEYS = {"account_id", "email", "hidden_at", "reviewed_by_account_id"}
SeedClient = Callable[[str | None], TestClient]


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


def _get(client: TestClient, query: str = "") -> dict[str, Any]:
    response = client.get(f"{QUEUE}{query}")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _waiting(client: TestClient) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = _get(client)["items"]
    return items


def _statements_for(db: Session, call: Callable[[], object]) -> int:
    """How many data statements (no savepoints) `call` runs on the test connection."""
    seen: list[str] = []

    def record(*args: Any) -> None:
        if "SAVEPOINT" not in args[2]:
            seen.append(args[2])

    bind = db.get_bind()
    event.listen(bind, "before_cursor_execute", record)
    try:
        call()
    finally:
        event.remove(bind, "before_cursor_execute", record)
    return len(seen)


def _author(db: Session, email: str) -> int:
    return db.scalars(select(Account.id).where(Account.email == f"{email}@tadrij.example")).one()


def test_the_queue_refuses_signed_out_students_and_other_owners(sign_in: SeedClient) -> None:  # noqa: F811
    for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
        assert sign_in(who).get(QUEUE).status_code == status, who
    assert sign_in("sara").get("/api/owner/paths/nope/review").status_code == 403
    assert sign_in("layla").get(QUEUE).status_code == 200
    assert sign_in("muna").get(QUEUE).status_code == 200
    assert sign_in("muna").get("/api/owner/paths/nope/review").status_code == 404


def test_the_parameters_are_validated(sign_in: SeedClient) -> None:  # noqa: F811
    layla = sign_in("layla")
    for bad in ("?tab=all", "?tab=", "?limit=0", "?limit=51", "?offset=-1", "?offset=10001"):
        assert layla.get(f"{QUEUE}{bad}").status_code == 422, bad
    assert _get(layla, "?limit=2&offset=1")["total"] == 5
    assert len(_get(layla, "?limit=2&offset=1")["items"]) == 2


def test_the_seeded_queue_has_five_waiting_oldest_first_with_the_duplicate(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    body = _get(layla)
    assert body["counts"] == {"waiting": 5, "snoozed": 0, "done": 10}
    assert (body["decided_today"], body["target_review_days"]) == (0, 3)
    assert isinstance(body["review_days"], int)
    items = body["items"]
    ages = [i["waiting_since"] for i in items]
    assert ages == sorted(ages)
    duplicates = [i for i in items if i["possible_duplicate"]]
    assert len(duplicates) == 1
    sara = duplicates[0]
    assert sara["checks"] == {"secure_link": True, "not_in_topic": False, "level_offered": True}
    assert sara["possible_duplicate"]["title"] == "تمرين: حلّ تعارض دمج خطوة بخطوة"
    assert all(i["checks"]["not_in_topic"] for i in items if i is not sara)
    assert not SECRET_KEYS & items[0].keys()
    assert not SECRET_KEYS & items[0]["author"].keys()
    assert items[0]["can_undo"] is False
    seed(db_session)
    seed(db_session)
    assert _get(layla)["counts"]["waiting"] == 5


def test_snooze_ends_exactly_at_its_date_and_counts_ignore_the_tab(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    old = clock.now() - timedelta(days=10)
    over = _make(
        db_session,
        status="snoozed",
        decided_at=None,
        snoozed_until=clock.now(),
        submitted_at=old,
        url="https://example.org/over",
    )
    ahead = _make(
        db_session,
        status="snoozed",
        decided_at=None,
        snoozed_until=clock.now() + timedelta(seconds=1),
        submitted_at=old,
        url="https://example.org/ahead",
    )
    waiting = _get(layla)
    assert waiting["items"][0]["id"] == over.id  # oldest first, back in the queue
    snoozed = _get(layla, "?tab=snoozed")
    assert [i["id"] for i in snoozed["items"]] == [ahead.id]
    for tab in ("waiting", "snoozed", "done"):
        assert _get(layla, f"?tab={tab}")["counts"] == {"waiting": 6, "snoozed": 1, "done": 10}


def test_done_is_newest_decision_first_and_hidden_or_foreign_rows_never_show(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    hidden = _make(db_session, url="https://example.org/h", hidden_at=clock.now())
    foreign_topic = db_session.scalars(
        select(Topic).join(Path).where(Path.slug == "data-analysis")
    ).first()
    assert foreign_topic is not None
    foreign = _make(
        db_session,
        url="https://example.org/f",
        status="in_review",
        decided_at=None,
        topic_id=foreign_topic.id,
    )
    done = _get(layla, "?tab=done")
    dates = [i["decided_at"] for i in done["items"]]
    assert dates == sorted(dates, reverse=True)
    seen = {
        i["id"]
        for tab in ("waiting", "snoozed", "done")
        for i in _get(layla, f"?tab={tab}")["items"]
    }
    assert hidden.id not in seen and foreign.id not in seen
    assert done["counts"]["done"] == 10


def test_decided_today_counts_decisions_of_the_app_day(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    _make(db_session, url="https://example.org/t1", decided_at=clock.now())
    _make(db_session, url="https://example.org/t2", decided_at=clock.now() - timedelta(days=1))
    assert _get(sign_in("layla"))["decided_today"] == 1


def test_trust_follows_accepted_of_decided(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")

    def khaled() -> dict[str, Any]:
        item = next(i for i in _waiting(layla) if i["topic"]["slug"] == "html")
        author: dict[str, Any] = item["author"]
        return author

    assert khaled() == {"name": khaled()["name"], "accepted": 2, "decided": 2, "trust": "trusted"}
    account = _author(db_session, "khaled")
    _make(
        db_session,
        account_id=account,
        url="https://example.org/k1",
        status="declined",
        reviewer_note="No.",
    )
    assert (khaled()["decided"], khaled()["trust"]) == (3, "new")  # 2 of 3 = 0.67
    _make(db_session, account_id=account, url="https://example.org/k2")
    assert (khaled()["accepted"], khaled()["decided"], khaled()["trust"]) == (3, 4, "trusted")
    sara = next(i for i in _waiting(layla) if i["possible_duplicate"])["author"]
    assert (sara["accepted"], sara["decided"], sara["trust"]) == (1, 1, "new")


def test_a_duplicate_is_the_same_link_or_title_of_an_accepted_row_of_the_topic(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    base = "https://example.org/Tadrij/x"
    _make(db_session, url=base, title="Hello   World")
    for url, title in (
        ("http://WWW.example.org/Tadrij/x/?a=1#top", "Something else"),
        ("https://example.org/other", "hello world"),
    ):
        row = _make(db_session, url=url, title=title, status="in_review", decided_at=None)
        item = next(i for i in _waiting(layla) if i["id"] == row.id)
        assert item["possible_duplicate"]["title"] == "Hello   World", url
        db_session.delete(row)
        db_session.flush()
    lone = _make(
        db_session,
        url="https://example.org/Tadrij/X",
        title="Unrelated one",
        status="in_review",
        decided_at=None,
    )
    assert next(i for i in _waiting(layla) if i["id"] == lone.id)["possible_duplicate"] is None


def test_the_statement_count_is_the_same_for_two_and_twenty_rows(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla = sign_in("layla")
    few = _statements_for(db_session, lambda: _get(layla, "?limit=2"))
    for number in range(20):
        _make(
            db_session,
            url=f"https://example.org/n{number}",
            status="in_review",
            decided_at=None,
            title=f"Row number {number}",
        )
    many = _statements_for(db_session, lambda: _get(layla, "?limit=20"))
    assert len(_get(layla, "?limit=20")["items"]) == 20
    assert few == many


def test_can_undo_is_true_for_the_deciders_own_fresh_decision(
    sign_in: SeedClient,  # noqa: F811
    db_session: Session,
) -> None:
    layla_id = _author(db_session, "layla")
    fresh = _make(db_session, url="https://example.org/u1", reviewed_by_account_id=layla_id)
    stale = _make(
        db_session,
        url="https://example.org/u2",
        reviewed_by_account_id=layla_id,
        decided_at=clock.now() - timedelta(seconds=31),
    )
    items = {i["id"]: i for i in _get(sign_in("layla"), "?tab=done")["items"]}
    assert items[fresh.id]["can_undo"] is True
    assert items[stale.id]["can_undo"] is False
    muna = {i["id"]: i for i in _get(sign_in("muna"), "?tab=done")["items"]}
    assert muna[fresh.id]["can_undo"] is False
