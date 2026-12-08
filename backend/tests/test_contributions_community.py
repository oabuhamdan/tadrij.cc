"""Community contributions (feature `community`): tables, seed, accepted list, useful votes.

Sign-in counters commit on their own connection, so the fixture below clears the auth buckets
(prior art `tests/test_course_tracking.py`).
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution, ContributionVote
from app.core import clock
from app.core.discovery import discover_seeds
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_roadmaps import _count_statements, _insert_path

LIST = "/api/paths/web-development/contributions"
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")


def _delete_auth_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
        )


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


def _signed_in(app_factory: AppFactory, email: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": email, "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def nour(app_factory: AppFactory) -> TestClient:
    """A browser signed in as Nour, who wrote four of the sample contributions."""
    return _signed_in(app_factory, "nour@tadrij.example")


@pytest.fixture
def muna(app_factory: AppFactory) -> TestClient:
    """A browser signed in as a second account (Muna wrote one accepted contribution)."""
    return _signed_in(app_factory, "muna@tadrij.example")


def _items(client: TestClient, query: str = "") -> list[dict[str, Any]]:
    response = client.get(f"{LIST}{query}")
    assert response.status_code == 200
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def _by_title(items: list[dict[str, Any]], title: str) -> dict[str, Any]:
    return next(item for item in items if item["title"] == title)


def _make(session: Session, **overrides: Any) -> Contribution:
    """A valid accepted contribution by Nour on javascript level 1, with `overrides`."""
    account = session.scalars(select(Account).where(Account.email == "nour@tadrij.example")).one()
    topic = session.scalars(
        select(Topic).join(Path).where(Path.slug == "web-development", Topic.slug == "javascript")
    ).one()
    values: dict[str, Any] = {
        "account_id": account.id,
        "topic_id": topic.id,
        "depth": 1,
        "kind": "article",
        "title": "A fine article",
        "url": "https://example.org/a",
        "reason": "It helps a lot",
        "status": "accepted",
        "submitted_at": clock.now(),
        "decided_at": clock.now(),
    }
    values.update(overrides)
    row = Contribution(**values)
    session.add(row)
    session.flush()
    return row


def _refused(session: Session, **overrides: Any) -> None:
    with pytest.raises(IntegrityError), session.begin_nested():
        _make(session, **overrides)


def test_the_database_refuses_invalid_rows_and_a_second_vote(db_session: Session) -> None:
    _refused(db_session, depth=0)
    _refused(db_session, depth=4)
    _refused(db_session, kind="podcast")
    _refused(db_session, status="pending")
    _refused(db_session, title="ab")
    _refused(db_session, reason="    ")
    _refused(db_session, useful_count=-1)
    _refused(db_session, status="declined", reviewer_note=None)
    _refused(db_session, status="changes_requested", reviewer_note=None)
    _refused(db_session, status="accepted", decided_at=None)
    _refused(db_session, reviewer_note="  ")
    first = _make(db_session)
    _refused(db_session)  # same topic, depth and url while open
    declined = _make(
        db_session, url="https://example.org/b", status="declined", reviewer_note="No."
    )
    _make(db_session, url=declined.url)  # a declined link may be sent again
    nour = first.account_id
    db_session.add(
        ContributionVote(contribution_id=first.id, account_id=nour, created_at=clock.now())
    )
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(
            ContributionVote(contribution_id=first.id, account_id=nour, created_at=clock.now())
        )
        db_session.flush()


def test_seeding_twice_changes_nothing_and_creates_the_samples(db_session: Session) -> None:
    def counts() -> tuple[int, int, int]:
        return (
            db_session.scalar(select(func.count()).select_from(Contribution)) or 0,
            db_session.scalar(select(func.count()).select_from(Account)) or 0,
            db_session.scalar(select(func.sum(Contribution.useful_count))) or 0,
        )

    before = counts()
    for step in discover_seeds():
        step.run(db_session)
    db_session.flush()
    assert counts() == before
    assert before[0] == 15  # eleven samples plus four waiting rows (review seed)
    emails = set(db_session.scalars(select(Account.email)))
    assert {"ahmad@tadrij.example", "khaled@tadrij.example"} <= emails


def test_the_list_has_only_accepted_rows_newest_decision_first(client: TestClient) -> None:
    items = _items(client)
    assert len(items) == 7  # six design cards plus Nour's accepted Git list
    assert "شرح الـ Closures بالأمثلة" not in {item["title"] for item in items}
    dates = [item["decided_at"] for item in items]
    assert dates == sorted(dates, reverse=True)
    first = items[0]
    assert first["title"] == "شرح مبسّط لـ async/await بالعربية"
    assert first["author_name"] == "أحمد يوسف"
    assert first["note"] == "أوضح شرح عربي رأيته لهذا الموضوع."
    assert (first["useful_count"], first["voted"], first["mine"]) == (54, False, False)
    assert (first["depth"], first["kind"], first["cover_url"]) == (
        2,
        "article",
        "https://picsum.photos/seed/web-development/640/360",
    )
    assert first["topic"]["slug"] == "javascript"
    assert first["topic"]["title"]["en"] == "JavaScript basics"
    body = client.get(LIST).json()
    assert (body["total"], body["limit"], body["offset"]) == (7, 12, 0)
    assert body["owner_name"]["en"] == "Layla Haddad"


def test_the_topic_and_depth_filters_and_the_paging_limits(client: TestClient) -> None:
    both = _items(client, "?topic=javascript&depth=2")
    assert {item["title"] for item in both} == {
        "شرح مبسّط لـ async/await بالعربية",
        "عشرة تمارين على المصفوفات مع الحلول",
    }
    assert len(_items(client, "?topic=git")) == 2
    assert _items(client, "?topic=no-such-topic") == []
    assert len(_items(client, "?limit=2")) == 2
    assert len(_items(client, "?limit=50")) == 7
    page = client.get(f"{LIST}?limit=3&offset=6").json()
    assert (len(page["items"]), page["total"]) == (1, 7)
    for bad in ("depth=0", "depth=4", "topic=Bad_Slug", f"topic={'a' * 65}", "limit=51", "limit=0"):
        response = client.get(f"{LIST}?{bad}")
        assert (response.status_code, response.json()["code"]) == (422, "validation_error"), bad


@pytest.mark.parametrize("slug", ["nope", "mobile-development", "a" * 65, "Web-Development"])
def test_an_unopened_or_malformed_path_is_one_404(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/paths/{slug}/contributions")
    assert response.status_code == 404
    assert response.json()["code"] == "path_not_found"


def test_a_draft_or_coming_soon_path_has_no_public_contributions(
    client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="hidden", status="draft")
    _insert_path(
        db_session,
        slug="soon",
        status="coming_soon",
        audience=None,
        owner_id=None,
        hours_essentials=None,
        hours_practitioner=None,
        hours_mastery=None,
    )
    for slug in ("hidden", "soon"):
        assert client.get(f"/api/paths/{slug}/contributions").status_code == 404


def test_hidden_rows_and_bad_stored_links_never_appear(
    client: TestClient, db_session: Session
) -> None:
    hidden = _make(db_session, title="Hidden one", url="https://example.org/h")
    hidden.hidden_at = clock.now()
    _make(db_session, title="Bad link", url="http://example.org/plain")
    db_session.flush()
    titles = {item["title"] for item in _items(client)}
    assert "Hidden one" not in titles
    assert "Bad link" not in titles
    assert len(titles) == 7


def test_the_response_never_has_private_fields(client: TestClient) -> None:
    first = _items(client)[0]
    assert set(first) == {
        "id", "kind", "title", "url", "note", "depth", "topic", "author_name",
        "decided_at", "useful_count", "voted", "mine", "cover_url",
    }  # fmt: skip
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert schemas["CommunityContribution"]["additionalProperties"] is False
    text = client.get(LIST).text
    for private in ("tadrij.example", "reason", "hidden_at", "reviewed_by", "account_id"):
        assert private not in text


def test_the_signed_in_viewer_sees_their_votes_in_one_extra_query(
    nour: TestClient, client: TestClient, db_session: Session, engine: Engine
) -> None:
    _make(db_session, title="Extra", url="https://example.org/extra")
    db_session.flush()
    with _count_statements(engine) as visitor:
        client.get(f"{LIST}?limit=2")
    with _count_statements(engine) as few:
        nour.get(f"{LIST}?limit=2")
    with _count_statements(engine) as many:
        nour.get(f"{LIST}?limit=6")
    assert len(many) == len(few)
    assert len(few) == len(visitor) + 1 + 1  # the viewer's session lookup and their votes


def test_a_vote_is_set_once_undone_and_shown_to_the_viewer(
    muna: TestClient, client: TestClient
) -> None:
    items = _items(muna)
    target = _by_title(items, "شرح مبسّط لـ async/await بالعربية")
    url = f"/api/contributions/{target['id']}/useful"
    assert muna.put(url).json() == {"useful_count": 55, "voted": True}
    assert muna.put(url).json() == {"useful_count": 55, "voted": True}  # idempotent
    after = _by_title(_items(muna), target["title"])
    assert (after["useful_count"], after["voted"]) == (55, True)
    assert _by_title(_items(client), target["title"])["voted"] is False
    assert muna.delete(url).json() == {"useful_count": 54, "voted": False}
    assert muna.delete(url).json() == {"useful_count": 54, "voted": False}


def test_one_account_cannot_move_another_accounts_vote(
    muna: TestClient, nour: TestClient, db_session: Session
) -> None:
    target = _by_title(_items(muna), "شرح مبسّط لـ async/await بالعربية")
    url = f"/api/contributions/{target['id']}/useful"
    muna.put(url)
    assert nour.delete(url).json() == {"useful_count": 55, "voted": False}
    assert nour.put(url).json() == {"useful_count": 56, "voted": True}
    votes = db_session.scalar(
        select(func.count())
        .select_from(ContributionVote)
        .where(ContributionVote.contribution_id == target["id"])
    )
    assert votes == 2


def test_voting_needs_an_account_a_csrf_token_and_someone_elses_accepted_row(
    app_factory: AppFactory, nour: TestClient, db_session: Session
) -> None:
    items = _items(nour)
    mine = _by_title(items, "قائمة أوامر Git التي أستخدمها يومياً")
    assert mine["mine"] is True
    visitor = with_csrf(client_for(app_factory()))
    for call in (visitor.put, visitor.delete):
        response = call(f"/api/contributions/{mine['id']}/useful")
        assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)
    no_token = client_for(app_factory())
    response = no_token.put(f"/api/contributions/{mine['id']}/useful")
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")
    own = nour.put(f"/api/contributions/{mine['id']}/useful")
    assert (own.status_code, own.json()["code"]) == (403, "forbidden")
    in_review = db_session.scalars(
        select(Contribution.id).where(Contribution.status == "in_review")
    ).first()
    assert in_review is not None
    hidden = _make(db_session, url="https://example.org/h2")
    hidden.hidden_at = clock.now()
    db_session.flush()
    for missing in (in_review, hidden.id, 2_000_000_000):
        response = nour.put(f"/api/contributions/{missing}/useful")
        assert (response.status_code, response.json()["code"]) == (404, "contribution_not_found")
    assert nour.put("/api/contributions/0/useful").status_code == 422


def test_the_count_stays_in_step_when_a_vote_row_already_exists(
    muna: TestClient, db_session: Session
) -> None:
    target = _by_title(_items(muna), "شرح مبسّط لـ async/await بالعربية")
    muna_id = db_session.scalars(
        select(Account.id).where(Account.email == "muna@tadrij.example")
    ).one()
    db_session.add(
        ContributionVote(contribution_id=target["id"], account_id=muna_id, created_at=clock.now())
    )
    db_session.execute(
        update(Contribution)
        .where(Contribution.id == target["id"])
        .values(useful_count=Contribution.useful_count + 1)
    )
    db_session.flush()
    assert muna.put(f"/api/contributions/{target['id']}/useful").json()["useful_count"] == 55
    assert _by_title(_items(muna), target["title"])["voted"] is True


def test_a_vote_on_a_contribution_of_a_path_that_is_not_live_is_a_404(
    client: TestClient, muna: TestClient, db_session: Session
) -> None:
    target_id = _items(client)[0]["id"]
    db_session.execute(update(Path).where(Path.slug == "web-development").values(status="draft"))
    db_session.flush()
    response = muna.put(f"/api/contributions/{target_id}/useful")
    assert (response.status_code, response.json()["code"]) == (404, "contribution_not_found")


def unlist_web_development_owner(db_session: Session) -> None:
    """Hide the web-development owner's trainer page (ADR 0018) for the rest of the test."""
    from app.trainers.models import Trainer

    owner_id = db_session.scalars(select(Path.owner_id).where(Path.slug == "web-development")).one()
    trainer = db_session.get(Trainer, owner_id)
    assert trainer is not None
    trainer.listed = False
    db_session.flush()
    db_session.expire_all()


def test_an_unlisted_owner_is_not_named_on_the_community_list(
    client: TestClient, db_session: Session
) -> None:
    unlist_web_development_owner(db_session)
    response = client.get("/api/paths/web-development/contributions")
    assert response.status_code == 200
    assert response.json()["owner_name"] is None
