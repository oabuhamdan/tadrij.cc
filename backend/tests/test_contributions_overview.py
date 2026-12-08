"""Path contributions overview and the Home "recent" list (feature `community-page`)."""

from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution
from app.core import clock
from app.roadmaps.models import Path
from tests.test_contributions_community import _make, unlist_web_development_owner
from tests.test_roadmaps import _count_statements

OVERVIEW = "/api/paths/web-development/contributions/overview"
RECENT = "/api/contributions/recent"


def _overview(client: TestClient) -> dict[str, Any]:
    response = client.get(OVERVIEW)
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def _nour_count(client: TestClient, db_session: Session) -> int:
    """How many accepted rows of Nour the top list counts (0 when she is not listed)."""
    name = db_session.scalars(
        select(Account.display_name).where(Account.email == "nour@tadrij.example")
    ).one()
    top = _overview(client)["top_contributors"]
    return next((c["count"] for c in top if c["name"] == name), 0)


def test_the_seeded_overview_has_the_design_numbers(client: TestClient) -> None:
    body = _overview(client)
    assert body["owner_name"]["en"] == "Layla Haddad"
    assert body["stats"]["accepted"] == 7
    assert body["stats"]["contributors"] == 6
    assert body["stats"]["review_days"] == 1
    top = body["top_contributors"]
    assert top[0]["name"] == "خالد ناصر"
    assert top[0]["count"] == 2
    assert len(top[0]["topics"]) == 2
    assert [c["count"] for c in top] == sorted((c["count"] for c in top), reverse=True)
    assert len(top) == 5
    slugs = [t["slug"] for t in body["topics"]]
    assert {"javascript", "git", "react", "html"} <= set(slugs)


def test_the_thirty_day_window_includes_the_boundary_and_not_day_thirty_one(
    client: TestClient, db_session: Session
) -> None:
    now = clock.now()
    # a recent row lifts Nour into the top five (ties sort by name), so her count can be read
    _make(db_session, url="https://example.org/b1", decided_at=now - timedelta(days=1))
    count_before = _nour_count(client, db_session)
    assert count_before > 0
    _make(db_session, url="https://example.org/b30", decided_at=now - timedelta(days=30))
    assert _nour_count(client, db_session) == count_before + 1
    _make(db_session, url="https://example.org/b31", decided_at=now - timedelta(days=31))
    assert _nour_count(client, db_session) == count_before + 1
    assert _overview(client)["stats"]["accepted"] == 10


def test_review_days_is_the_rounded_mean_over_decided_rows(
    client: TestClient, db_session: Session
) -> None:
    now = clock.now()
    _make(db_session, url="https://example.org/slow", submitted_at=now - timedelta(days=40))
    # seeded rows took 1 day each; one 40-day row among 12 decided rows
    assert _overview(client)["stats"]["review_days"] == 5


def test_hidden_and_in_review_rows_count_in_nothing(
    client: TestClient, db_session: Session
) -> None:
    before = _overview(client)["stats"]
    hidden = _make(db_session, url="https://example.org/h")
    hidden.hidden_at = clock.now()
    _make(
        db_session,
        url="https://example.org/r",
        status="in_review",
        decided_at=None,
        submitted_at=clock.now() - timedelta(days=90),
    )
    db_session.flush()
    assert _overview(client)["stats"] == before


def test_review_days_is_null_without_decided_rows(client: TestClient, db_session: Session) -> None:
    db_session.execute(update(Contribution).values(decided_at=None, status="in_review"))
    stats = _overview(client)["stats"]
    assert stats == {"accepted": 0, "contributors": 0, "review_days": None}
    body = _overview(client)
    assert body["top_contributors"] == []
    assert body["topics"] == []


@pytest.mark.parametrize("slug", ["nope", "Bad_Slug", "x" * 65])
def test_an_unknown_path_overview_is_one_404(client: TestClient, slug: str) -> None:
    response = client.get(f"/api/paths/{slug}/contributions/overview")
    assert (response.status_code, response.json()["code"]) == (404, "path_not_found")


def test_a_draft_path_overview_is_a_404(client: TestClient, db_session: Session) -> None:
    db_session.execute(update(Path).where(Path.slug == "web-development").values(status="draft"))
    assert client.get(OVERVIEW).status_code == 404


def test_the_overview_has_no_ids_or_emails_and_a_fixed_statement_count(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    text = client.get(OVERVIEW).text
    assert "@" not in text
    assert '"id"' not in text
    assert "account" not in text
    with _count_statements(engine) as few:
        client.get(OVERVIEW)
    for n in range(4):
        _make(db_session, url=f"https://example.org/many-{n}")
    with _count_statements(engine) as many:
        client.get(OVERVIEW)
    assert len(many) == len(few)


def test_recent_returns_the_latest_accepted_with_the_total(client: TestClient) -> None:
    body = client.get(RECENT).json()
    assert body["total_accepted"] == 7
    assert len(body["items"]) == 3
    first = body["items"][0]
    assert first["author_name"] == "أحمد يوسف"
    assert (first["kind"], first["depth"]) == ("article", 2)
    assert first["topic"]["en"] == "JavaScript basics"
    assert first["path_slug"] == "web-development"
    assert first["owner_name"]["en"] == "Layla Haddad"
    dates = [item["decided_at"] for item in body["items"]]
    assert dates == sorted(dates, reverse=True)
    assert len(client.get(f"{RECENT}?limit=6").json()["items"]) == 6
    assert len(client.get(f"{RECENT}?limit=1").json()["items"]) == 1


@pytest.mark.parametrize("limit", ["0", "7", "x"])
def test_recent_limit_outside_one_to_six_is_422(client: TestClient, limit: str) -> None:
    assert client.get(f"{RECENT}?limit={limit}").status_code == 422


def test_recent_leaves_out_hidden_rows_and_draft_paths(
    client: TestClient, db_session: Session
) -> None:
    hidden = _make(db_session, url="https://example.org/h")
    hidden.hidden_at = clock.now()
    db_session.flush()
    assert client.get(RECENT).json()["total_accepted"] == 7
    db_session.execute(update(Path).where(Path.slug == "web-development").values(status="draft"))
    body = client.get(RECENT).json()
    assert (body["items"], body["total_accepted"]) == ([], 0)


def test_an_unlisted_owner_is_not_named_on_the_overview_or_recent_list(
    client: TestClient, db_session: Session
) -> None:
    unlist_web_development_owner(db_session)
    assert _overview(client)["owner_name"] is None
    items = client.get(RECENT).json()["items"]
    web = [i for i in items if i["path_slug"] == "web-development"]
    assert web
    assert all(i["owner_name"] is None for i in web)
