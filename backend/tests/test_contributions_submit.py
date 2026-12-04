"""Sending a suggestion (feature `submit`): validation, link rules, cap, duplicates, throttling."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions import router, submission
from app.contributions.models import Contribution
from app.contributions.schemas import ContributionIn
from app.core import clock
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path, Topic
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_contributions_community import AUTH_BUCKETS, NOT_SIGNED_IN, _make, _signed_in
from tests.test_roadmaps import _count_statements, _insert_path

CREATE = "/api/paths/web-development/topics/javascript/contributions"
BUCKETS = (*AUTH_BUCKETS, "contribute", "contribute-account")


def _delete_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture(autouse=True)
def fresh_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection: start and end each test empty."""
    _delete_buckets(engine)
    yield
    _delete_buckets(engine)


@pytest.fixture
def nour(app_factory: AppFactory, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A browser signed in as Nour (two open and two decided sample contributions).

    The per-account limit is lifted so a test can send many forms; the throttling tests build
    their own browser with `_strict_nour`.
    """
    monkeypatch.setattr(router, "ACCOUNT_SENDS_PER_MINUTE", 1000)
    return _signed_in(app_factory, "nour@tadrij.example")


def _strict_nour(app_factory: AppFactory) -> TestClient:
    """Nour with the real per-account limit (5 a minute)."""
    return _signed_in(app_factory, "nour@tadrij.example")


def _form(**overrides: Any) -> dict[str, Any]:
    form: dict[str, Any] = {
        "kind": "article",
        "depth": 1,
        "title": "A fine closures guide",
        "url": "https://Example.org/guide",
        "reason": "It explains closures with small examples.",
    }
    form.update(overrides)
    return form


def _send(client: TestClient, **overrides: Any) -> Any:
    return client.post(CREATE, json=_form(**overrides))


def test_a_student_sends_a_suggestion_that_starts_in_review(nour: TestClient) -> None:
    response = _send(nour)
    assert response.status_code == 201
    body = response.json()
    assert (body["status"], body["kind"], body["depth"], body["can_resend"]) == (
        "in_review",
        "article",
        1,
        False,
    )
    assert body["url"] == "https://example.org/guide"  # normalized host
    assert body["topic"]["slug"] == "javascript"
    assert body["path"]["slug"] == "web-development"
    assert body["note"] is None
    assert body["submitted_at"].startswith(clock.now().isoformat()[:16])
    assert "account_id" not in body


def test_title_and_reason_boundaries(nour: TestClient) -> None:
    def fields(**kw: Any) -> tuple[int, dict[str, str]]:
        response = _send(nour, **kw)
        refused = response.status_code == 422
        return response.status_code, response.json()["fields"] if refused else {}

    assert fields(title="ab") == (422, {"title": "too_short"})
    assert fields(title="  a  ") == (422, {"title": "too_short"})
    assert fields(title="abc", url="https://example.org/t3")[0] == 201
    assert fields(title="a" * 160, url="https://example.org/t160")[0] == 201
    assert fields(title="a" * 161) == (422, {"title": "too_long"})
    assert fields(reason="abcd") == (422, {"reason": "too_short"})
    assert fields(reason="abcde", url="https://example.org/r5")[0] == 201
    assert fields(reason="a" * 300, url="https://example.org/r300")[0] == 201
    assert fields(reason="a" * 301) == (422, {"reason": "too_long"})


def test_text_is_collapsed_and_refused_when_it_hides_or_steers(nour: TestClient) -> None:
    ok = _send(nour, title="  Many   spaces\t here\nagain  ")
    assert ok.json()["title"] == "Many spaces here again"
    for bad in (
        "bad\x00title",
        "RLO " + chr(0x202E) + " title",
        "iso " + chr(0x2066) + " title",
    ):
        assert _send(nour, title=bad).json()["fields"] == {"title": "invalid_format"}, repr(bad)
    assert _send(nour, title=chr(0x200B) * 4).json()["fields"] == {"title": "too_short"}
    assert _send(nour, reason="x" + chr(0x2029) + "y long reason").json()["fields"] == {
        "reason": "invalid_format"
    }
    assert _send(nour, reason="\x07 bell and more text").json()["fields"] == {
        "reason": "invalid_format"
    }
    # A script stays plain text: stored as typed, never HTML.
    stored = _send(nour, title="<script>alert(1)</script>", url="https://example.org/x")
    assert stored.json()["title"] == "<script>alert(1)</script>"


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org/a",
        "javascript:alert(1)",
        "data:text/html,hi",
        "https://user:pw@example.org/a",
        "https://192.168.0.1/a",
        "https://[::1]/a",
        "https://exa mple.org/a",
        "https://example.org/" + "a" * 2030,
        "",
    ],
)
def test_a_bad_link_is_invalid_url(nour: TestClient, url: str) -> None:
    response = _send(nour, url=url)
    assert response.status_code == 422
    assert response.json()["fields"] == {"url": "invalid_url"}


def test_kind_and_depth_are_checked(nour: TestClient) -> None:
    assert _send(nour, kind="cheatsheet").json()["fields"] == {"kind": "invalid_choice"}
    assert _send(nour, kind="podcast").status_code == 422
    for depth in (0, 4):
        assert _send(nour, depth=depth).json()["fields"] == {"depth": "out_of_range"}
    too_deep = nour.post(
        "/api/paths/web-development/topics/git/contributions",
        json=_form(depth=3, url="https://example.org/deep"),
    )
    assert (too_deep.status_code, too_deep.json()["code"]) == (422, "level_not_available")
    assert too_deep.json()["fields"] == {"depth": "invalid_choice"}
    assert _send(nour, depth=3, url="https://example.org/d3").status_code == 201


def test_extra_fields_are_refused(nour: TestClient) -> None:
    response = _send(nour, account_id=7)
    assert response.status_code == 422
    assert "account_id" in response.json()["fields"]


def test_unknown_paths_and_topics_are_404(nour: TestClient, db_session: Session) -> None:
    _insert_path(db_session, slug="hidden", status="draft")
    for path in ("nope", "hidden", "Bad_Slug", "a" * 65):
        response = nour.post(f"/api/paths/{path}/topics/javascript/contributions", json=_form())
        assert (response.status_code, response.json()["code"]) == (404, "path_not_found"), path
    topic_kinds = db_session.execute(
        select(Topic.slug, Topic.kind).join(Path).where(Path.slug == "web-development")
    ).all()
    non_topic = next(slug for slug, kind in topic_kinds if kind != "topic")
    for topic in ("nope", non_topic, "Bad_Slug"):
        url = f"/api/paths/web-development/topics/{topic}/contributions"
        response = nour.post(url, json=_form())
        assert (response.status_code, response.json()["code"]) == (404, "topic_not_found"), topic


def test_signed_out_and_missing_csrf_are_refused(client: TestClient, nour: TestClient) -> None:
    signed_out = with_csrf(client).post(CREATE, json=_form())
    assert (signed_out.status_code, signed_out.json()) == (401, NOT_SIGNED_IN)
    targets = client.get("/api/contributions/targets")
    assert (targets.status_code, targets.json()) == (401, NOT_SIGNED_IN)
    nour.headers.pop("x-csrf-token", None)
    response = nour.post(CREATE, json=_form())
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


def test_the_same_open_link_is_a_duplicate_even_for_another_account(
    nour: TestClient, app_factory: AppFactory
) -> None:
    assert _send(nour).status_code == 201
    again = _send(nour, url="https://example.org/guide#other-fragment-is-another-link")
    assert again.status_code == 201
    muna = _signed_in(app_factory, "muna@tadrij.example")
    clash = _send(muna, url="https://example.org/guide")
    assert (clash.status_code, clash.json()["code"]) == (409, "duplicate_contribution")
    assert clash.json()["fields"] == {"url": "duplicate"}
    other_level = _send(muna, depth=2, url="https://example.org/guide")
    assert other_level.status_code == 201


def test_a_declined_link_may_be_sent_again(nour: TestClient, db_session: Session) -> None:
    created = _send(nour).json()
    row = db_session.get(Contribution, created["id"])
    assert row is not None
    row.status, row.reviewer_note, row.decided_at = "declined", "No.", clock.now()
    db_session.flush()
    assert _send(nour).status_code == 201


def test_the_twenty_first_open_contribution_is_refused(
    nour: TestClient, db_session: Session
) -> None:
    nour_open = 2  # Nour's in-review and changes-requested sample contributions
    for n in range(20 - nour_open):
        _make(db_session, url=f"https://example.org/open-{n}", status="in_review", decided_at=None)
    count = db_session.scalar(
        select(func.count())
        .select_from(Contribution)
        .join(Account, Account.id == Contribution.account_id)
        .where(
            Account.email == "nour@tadrij.example",
            Contribution.status.in_(("in_review", "changes_requested", "snoozed")),
        )
    )
    assert count == 20
    refused = _send(nour, url="https://example.org/over")
    assert (refused.status_code, refused.json()["code"]) == (409, "too_many_open")


def test_the_sixth_send_in_a_minute_is_rate_limited_until_the_next_minute(
    app_factory: AppFactory,
) -> None:
    nour = _strict_nour(app_factory)
    codes = [_send(nour, url=f"https://example.org/rate-{n}").status_code for n in range(6)]
    assert codes == [201] * 5 + [429]
    refused = _send(nour, url="https://example.org/rate-x")
    assert refused.json()["code"] == "rate_limited"
    assert 1 <= int(refused.headers["retry-after"]) <= 60
    later = with_csrf(client_for(app_factory(app_now="2026-10-20T17:05:00+03:00")))
    sign_in = {"email": "nour@tadrij.example", "password": get_settings().demo_account_password}
    assert later.post("/api/auth/sign-in", json=sign_in).status_code == 200
    assert _send(later, url="https://example.org/rate-later").status_code == 201


def test_the_address_bucket_limits_twenty_sends_a_minute(client: TestClient) -> None:
    browser = with_csrf(client)
    codes = [browser.post(CREATE, json=_form()).status_code for _ in range(21)]
    assert codes == [401] * 20 + [429]


def test_targets_list_live_paths_and_topics_with_levels(
    nour: TestClient, db_session: Session, engine: Engine
) -> None:
    _insert_path(db_session, slug="hidden", status="draft")
    with _count_statements(engine) as statements:
        response = nour.get("/api/contributions/targets")
    assert response.status_code == 200
    paths = response.json()
    assert "hidden" not in {p["slug"] for p in paths}
    web = next(p for p in paths if p["slug"] == "web-development")
    levels = {t["slug"]: t["available_levels"] for t in web["topics"]}
    assert levels["git"] == [1]
    assert levels["javascript"] == [1, 2, 3]
    assert next(t["slug"] for t in web["topics"]) == "html"
    assert len(statements) <= 6  # session, path, topics, levels (plus sign-in lookup)


def test_two_parallel_sends_cannot_pass_the_open_cap_together(engine: Engine) -> None:
    with Session(engine) as setup:
        account = Account(
            email="cap-race@tadrij.example",
            display_name="Cap Race",
            password_hash="x",
            created_at=clock.now(),
        )
        setup.add(account)
        setup.flush()
        topic = setup.scalars(
            select(Topic).join(Path).where(Path.slug == "web-development", Topic.slug == "git")
        ).one()
        for n in range(19):
            setup.add(
                Contribution(
                    account_id=account.id,
                    topic_id=topic.id,
                    depth=1,
                    kind="article",
                    title="Existing one",
                    url=f"https://example.org/race-{n}",
                    reason="Existing reason",
                    submitted_at=clock.now(),
                )
            )
        setup.commit()
        account_id = account.id

    def send(n: int) -> str:
        form = ContributionIn(
            kind="article",
            depth=1,
            title="Racing send",
            url=f"https://example.org/racing-{n}",
            reason="Racing reason",
        )
        with Session(engine) as session:
            try:
                submission.submit(session, account_id, "web-development", "git", form)
                session.commit()
            except ApiError as error:
                session.rollback()
                return error.code
            return "ok"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(send, [1, 2]))
        assert results == ["ok", "too_many_open"]
    finally:
        with Session(engine) as cleanup:
            cleanup.execute(delete(Account).where(Account.id == account_id))
            cleanup.commit()
