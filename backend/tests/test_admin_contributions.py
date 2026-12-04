"""Reports of contributions (spec feature 1 `reports`): report, list, hide, keep, undo, restore."""

import logging
import threading
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, select, update
from sqlalchemy.orm import Session

from app.admin_contributions import reports_service
from app.admin_contributions import seed as reports_seed
from app.admin_contributions.models import ContributionReport
from app.auth.models import Account
from app.contributions.models import Contribution
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf

BUCKETS = ("sign-in", "sign-in-email", "report", "report-account", "admin-write")
REPORTS = "/api/admin/reports"


def _clear(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""
    _clear(engine)
    yield None
    _clear(engine)


def _signed_in(app_factory: AppFactory, who: str) -> TestClient:
    browser = with_csrf(client_for(app_factory()))
    body = {"email": f"{who}@tadrij.example", "password": get_settings().demo_account_password}
    assert browser.post("/api/auth/sign-in", json=body).status_code == 200
    return browser


@pytest.fixture
def admin(app_factory: AppFactory) -> TestClient:
    return _signed_in(app_factory, "muna")


@pytest.fixture
def ahmad(app_factory: AppFactory) -> TestClient:
    return _signed_in(app_factory, "ahmad")


def _contribution(db: Session, title: str) -> Contribution:
    return db.scalars(select(Contribution).where(Contribution.title == title)).one()


def _id_of(db: Session, key: str) -> int:
    return db.scalars(
        select(Contribution.id).where(Contribution.url.like(f"%/community/{key}"))
    ).one()


def _public_titles(client: TestClient) -> set[str]:
    body = client.get("/api/paths/web-development/contributions?limit=50").json()
    return {item["title"] for item in body["items"]}


def _report_ids(admin: TestClient, state: str = "all") -> list[dict[str, Any]]:
    response = admin.get(f"{REPORTS}?state={state}")
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()["items"]
    return items


def _report_of(admin: TestClient, key: str, db: Session) -> dict[str, Any]:
    wanted = _id_of(db, key)
    return next(r for r in _report_ids(admin) if r["contribution"]["id"] == wanted)


def test_the_two_seeded_reports_list_without_private_fields(
    admin: TestClient, db_session: Session
) -> None:
    body = admin.get(REPORTS).json()
    assert body["total"] == 2
    assert body["open"] == 2
    first = body["items"][0]
    assert set(first) == {"id", "state", "reason", "reported_at", "contribution"}
    assert set(first["contribution"]) == {"id", "title", "author", "path", "topic", "hidden"}
    assert first["contribution"]["author"] == {"name": "أحمد يوسف"}
    assert set(first["contribution"]["path"]) == {"slug", "title"}
    text = admin.get(REPORTS).text
    assert "tadrij.example" not in text
    assert "reporter" not in text


def test_the_list_filters_by_state_and_keeps_the_open_count(
    admin: TestClient, db_session: Session
) -> None:
    first = _report_ids(admin)[0]
    assert admin.post(f"{REPORTS}/{first['id']}/keep").status_code == 200
    assert [r["state"] for r in _report_ids(admin)] == ["open", "kept"]
    resolved = admin.get(f"{REPORTS}?state=resolved").json()
    assert [r["state"] for r in resolved["items"]] == ["kept"]
    assert resolved["open"] == 1
    assert [r["state"] for r in _report_ids(admin, "open")] == ["open"]


@pytest.mark.parametrize(
    "query", ["?state=nope", "?limit=0", "?limit=101", "?offset=-1", "?offset=10001"]
)
def test_list_parameters_out_of_range_are_422(admin: TestClient, query: str) -> None:
    assert admin.get(f"{REPORTS}{query}").status_code == 422


def test_the_list_query_count_is_fixed(admin: TestClient, db_session: Session) -> None:
    def count_for(query: str) -> int:
        seen: list[str] = []

        def record(*args: object) -> None:
            seen.append("q")

        engine = db_session.get_bind()
        event.listen(engine, "before_cursor_execute", record)
        try:
            assert admin.get(f"{REPORTS}{query}").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", record)
        return len(seen)

    assert count_for("?limit=1") == count_for("?limit=100")


def test_a_learner_reports_once_and_a_repeat_is_409(ahmad: TestClient, db_session: Session) -> None:
    target = _id_of(db_session, "react-todo")
    url = f"/api/community/contributions/{target}/report"
    first = ahmad.post(url, json={"reason": "Wrong link"})
    assert first.status_code == 201
    assert first.json() == {"status": "reported"}
    again = ahmad.post(url, json={"reason": "Wrong link"})
    assert again.status_code == 409
    assert again.json()["code"] == "already_reported"
    stored = db_session.scalar(
        select(func.count())
        .select_from(ContributionReport)
        .where(ContributionReport.contribution_id == target)
    )
    assert stored == 2


def test_the_author_and_unreportable_contributions_are_one_404(
    ahmad: TestClient, db_session: Session
) -> None:
    own = _id_of(db_session, "async-await")
    in_review = _id_of(db_session, "closures")
    hidden = _contribution(db_session, "دليل Flexbox المصوّر بالعربية")
    hidden.hidden_at = db_session.scalar(select(func.now()))
    draft_path = _contribution(db_session, "قائمة أوامر Git التي أستخدمها يومياً")
    db_session.commit()  # a refused request rolls the session back to its last commit
    for target in (own, in_review, hidden.id, 999999):
        response = ahmad.post(
            f"/api/community/contributions/{target}/report", json={"reason": "Wrong link"}
        )
        assert response.status_code == 404, target
        assert response.json()["code"] == "contribution_not_found"
    db_session.execute(update(Path).where(Path.slug == "web-development").values(status="draft"))
    db_session.commit()
    response = ahmad.post(
        f"/api/community/contributions/{draft_path.id}/report", json={"reason": "Wrong link"}
    )
    assert response.status_code == 404


@pytest.mark.parametrize(
    ("reason", "status"),
    [
        ("abcd", 422),
        ("abcde", 201),
        ("x" * 300, 201),
        ("x" * 301, 422),
        ("      ", 422),
        ("bad\x07reason", 422),
    ],
)
def test_the_reason_has_5_to_300_clean_characters(
    ahmad: TestClient, db_session: Session, reason: str, status: int
) -> None:
    target = _id_of(db_session, "react-todo")
    response = ahmad.post(f"/api/community/contributions/{target}/report", json={"reason": reason})
    assert response.status_code == status, response.text


def test_a_sixth_report_in_a_minute_is_429(ahmad: TestClient, db_session: Session) -> None:
    target = _id_of(db_session, "react-todo")
    url = f"/api/community/contributions/{target}/report"
    codes = [ahmad.post(url, json={"reason": "Wrong link"}).status_code for _ in range(6)]
    assert codes == [201, 409, 409, 409, 409, 429]


def test_reporting_needs_sign_in_csrf_and_a_strict_body(
    app_factory: AppFactory, ahmad: TestClient, db_session: Session
) -> None:
    target = _id_of(db_session, "react-todo")
    url = f"/api/community/contributions/{target}/report"
    visitor = with_csrf(client_for(app_factory()))
    assert visitor.post(url, json={"reason": "Wrong link"}).json()["code"] == "not_signed_in"
    del ahmad.headers["X-CSRF-Token"]
    assert ahmad.post(url, json={"reason": "Wrong link"}).json()["code"] == "csrf_failed"
    with_csrf(ahmad)
    assert ahmad.post(url, json={"reason": "Wrong link", "extra": 1}).status_code == 422
    assert ahmad.post("/api/community/contributions/0/report", json={}).status_code == 422


def test_hide_resolves_all_open_reports_and_removes_it_from_the_public(
    admin: TestClient, ahmad: TestClient, db_session: Session
) -> None:
    target = _contribution(db_session, "بناء قائمة مهام بـ React في 20 دقيقة")
    ahmad.post(f"/api/community/contributions/{target.id}/report", json={"reason": "Wrong link"})
    reports = [r for r in _report_ids(admin) if r["contribution"]["id"] == target.id]
    assert len(reports) == 2
    hidden = admin.post(f"{REPORTS}/{reports[0]['id']}/hide")
    assert hidden.status_code == 200
    assert hidden.json()["state"] == "hidden"
    assert hidden.json()["contribution"]["hidden"] is True
    assert {r["state"] for r in _report_ids(admin) if r["contribution"]["id"] == target.id} == {
        "hidden"
    }
    assert target.title not in _public_titles(admin)
    again = admin.post(f"{REPORTS}/{reports[0]['id']}/hide")
    assert again.status_code == 200
    assert again.json() == hidden.json()


def test_reopening_a_hide_restores_it_and_reopens_every_report_it_resolved(
    admin: TestClient, ahmad: TestClient, db_session: Session
) -> None:
    target = _contribution(db_session, "بناء قائمة مهام بـ React في 20 دقيقة")
    ahmad.post(f"/api/community/contributions/{target.id}/report", json={"reason": "Wrong link"})
    reports = [r for r in _report_ids(admin) if r["contribution"]["id"] == target.id]
    admin.post(f"{REPORTS}/{reports[0]['id']}/hide")
    reopened = admin.post(f"{REPORTS}/{reports[0]['id']}/reopen")
    assert reopened.json()["state"] == "open"
    assert reopened.json()["contribution"]["hidden"] is False
    states = {r["state"] for r in _report_ids(admin) if r["contribution"]["id"] == target.id}
    assert states == {"open"}
    assert target.title in _public_titles(admin)


def test_keep_resolves_only_that_report_and_undo_reopens_it(
    admin: TestClient, db_session: Session
) -> None:
    first, second = _report_ids(admin)
    kept = admin.post(f"{REPORTS}/{first['id']}/keep")
    assert kept.json()["state"] == "kept"
    assert kept.json()["contribution"]["hidden"] is False
    assert admin.post(f"{REPORTS}/{first['id']}/keep").json() == kept.json()
    assert first["contribution"]["title"] in _public_titles(admin)
    assert [r["state"] for r in _report_ids(admin)] == ["open", "kept"]
    assert admin.post(f"{REPORTS}/{first['id']}/reopen").json()["state"] == "open"
    assert {r["state"] for r in _report_ids(admin)} == {"open"}
    assert second["state"] == "open"


def test_an_unknown_report_is_404_and_ids_are_range_checked(admin: TestClient) -> None:
    for action in ("hide", "keep", "reopen"):
        response = admin.post(f"{REPORTS}/999999/{action}")
        assert response.status_code == 404
        assert response.json()["code"] == "report_not_found"
        assert admin.post(f"{REPORTS}/0/{action}").status_code == 422
    assert admin.post("/api/admin/contributions/0/restore").status_code == 422


def test_restore_clears_the_hide_and_turns_hidden_reports_into_kept(
    admin: TestClient, db_session: Session
) -> None:
    report = _report_ids(admin)[0]
    target = report["contribution"]["id"]
    admin.post(f"{REPORTS}/{report['id']}/hide")
    url = f"/api/admin/contributions/{target}/restore"
    restored = admin.post(url)
    assert restored.status_code == 200
    assert restored.json() == {"id": target, "hidden": False}
    assert admin.post(url).json() == restored.json()
    assert report["contribution"]["title"] in _public_titles(admin)
    assert [r["state"] for r in _report_ids(admin) if r["id"] == report["id"]] == ["kept"]
    missing = admin.post("/api/admin/contributions/999999/restore")
    assert missing.status_code == 404
    assert missing.json()["code"] == "contribution_not_found"


def test_every_write_locks_the_contribution_row(admin: TestClient, db_session: Session) -> None:
    statements: list[str] = []

    def record(conn: object, cursor: object, statement: str, *rest: object) -> None:
        statements.append(statement)

    report = _report_ids(admin)[0]
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        for action in ("hide", "reopen", "keep"):
            statements.clear()
            admin.post(f"{REPORTS}/{report['id']}/{action}")
            assert any("FOR UPDATE" in s and "contributions" in s for s in statements), action
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_hiding_removes_the_contribution_from_the_review_queue_and_overview(
    admin: TestClient, db_session: Session
) -> None:
    report = _report_ids(admin)[0]
    admin.post(f"{REPORTS}/{report['id']}/hide")
    row = db_session.get(Contribution, report["contribution"]["id"])
    assert row is not None
    db_session.refresh(row)
    assert row.hidden_at is not None
    assert row.status == "accepted"


def test_each_route_refuses_signed_out_students_and_owners(
    app_factory: AppFactory, ahmad: TestClient, db_session: Session
) -> None:
    layla = _signed_in(app_factory, "layla")
    visitor = with_csrf(client_for(app_factory()))
    routes = [
        ("get", REPORTS),
        ("post", f"{REPORTS}/1/hide"),
        ("post", f"{REPORTS}/1/keep"),
        ("post", f"{REPORTS}/1/reopen"),
        ("post", "/api/admin/contributions/1/restore"),
    ]
    for method, url in routes:
        assert getattr(visitor, method)(url).json()["code"] == "not_signed_in", url
        for who in (ahmad, layla):
            response = getattr(who, method)(url)
            assert response.status_code == 403, url
            assert response.json()["code"] == "forbidden"


def test_admin_writes_need_csrf_and_are_rate_limited(admin: TestClient) -> None:
    report = _report_ids(admin)[0]
    token = admin.headers.pop("X-CSRF-Token")
    assert admin.post(f"{REPORTS}/{report['id']}/keep").json()["code"] == "csrf_failed"
    admin.headers["X-CSRF-Token"] = token
    codes = [admin.post(f"{REPORTS}/{report['id']}/keep").status_code for _ in range(40)]
    assert 429 in codes


def test_seeding_twice_adds_two_open_reports_and_hides_nothing(db_session: Session) -> None:
    reports_seed.seed(db_session)
    reports_seed.seed(db_session)
    assert db_session.scalar(select(func.count()).select_from(ContributionReport)) == 2
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Contribution)
            .where(Contribution.hidden_at.is_not(None))
        )
        == 0
    )
    reporters = set(
        db_session.scalars(
            select(Account.email).join(
                ContributionReport, ContributionReport.reporter_account_id == Account.id
            )
        )
    )
    assert reporters == {"muna@tadrij.example", "nour@tadrij.example"}


def test_one_account_is_throttled_across_addresses(
    app_factory: AppFactory, db_session: Session
) -> None:
    target = _id_of(db_session, "react-todo")
    url = f"/api/community/contributions/{target}/report"
    body = {"email": "ahmad@tadrij.example", "password": get_settings().demo_account_password}
    codes = []
    for address in ("10.0.0.1", "10.0.0.2"):
        browser = with_csrf(client_for(app_factory(), (address, 50000)))
        assert browser.post("/api/auth/sign-in", json=body).status_code == 200
        calls = 5 if address == "10.0.0.1" else 1
        codes += [
            browser.post(url, json={"reason": "Wrong link"}).status_code for _ in range(calls)
        ]
    assert codes == [201, 409, 409, 409, 409, 429]


def test_a_moderation_that_conflicts_with_the_resolution_is_409(admin: TestClient) -> None:
    first, second = _report_ids(admin)
    admin.post(f"{REPORTS}/{first['id']}/keep")
    admin.post(f"{REPORTS}/{second['id']}/hide")
    refused = admin.post(f"{REPORTS}/{first['id']}/hide")
    assert refused.status_code == 409
    assert refused.json()["code"] == "report_already_resolved"
    assert admin.post(f"{REPORTS}/{second['id']}/keep").status_code == 409
    states = {r["id"]: r["state"] for r in _report_ids(admin)}
    assert states == {first["id"]: "kept", second["id"]: "hidden"}


def test_reopening_an_open_report_changes_and_logs_nothing(
    admin: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    report = _report_ids(admin)[0]
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        response = admin.post(f"{REPORTS}/{report['id']}/reopen")
    assert response.json()["state"] == "open"
    assert "admin.report_reopened" not in caplog.text


def test_hide_racing_with_keep_waits_and_ends_consistent(engine: Engine) -> None:
    """Two real sessions: keep waits for the uncommitted hide, then is refused."""
    with Session(engine) as setup, setup.begin():
        hidden_report = setup.scalars(
            select(ContributionReport).order_by(ContributionReport.id)
        ).first()
        assert hidden_report is not None
        contribution_id = hidden_report.contribution_id
        other = setup.scalars(
            select(Account.id).where(Account.email == "ahmad@tadrij.example")
        ).one()
        admin_id = setup.scalars(
            select(Account.id).where(Account.email == "muna@tadrij.example")
        ).one()
        extra = ContributionReport(
            contribution_id=contribution_id,
            reporter_account_id=other,
            reason="Race test",
            created_at=hidden_report.created_at,
        )
        setup.add(extra)
        setup.flush()
        hide_id, keep_id = hidden_report.id, extra.id
    first, second = Session(engine), Session(engine)
    outcome: list[str] = []

    def keeps() -> None:
        try:
            reports_service.keep(second, keep_id, admin_id)
            second.commit()
            outcome.append("kept")
        except ApiError as refused:
            second.rollback()
            outcome.append(refused.code)

    try:
        reports_service.hide(first, hide_id, admin_id)
        thread = threading.Thread(target=keeps)
        thread.start()
        thread.join(timeout=0.7)
        assert thread.is_alive(), "keep must wait for the hide's row lock"
        first.commit()
        thread.join(timeout=5)
        assert outcome == ["report_already_resolved"]
        with Session(engine) as check:
            assert (
                check.scalar(
                    select(Contribution.hidden_at).where(Contribution.id == contribution_id)
                )
                is not None
            )
            states = set(
                check.scalars(
                    select(ContributionReport.resolution).where(
                        ContributionReport.contribution_id == contribution_id
                    )
                )
            )
            assert states == {"hidden"}
    finally:
        first.close()
        second.close()
        with Session(engine) as cleanup, cleanup.begin():
            cleanup.execute(delete(ContributionReport).where(ContributionReport.id == keep_id))
            cleanup.execute(
                update(ContributionReport)
                .where(ContributionReport.contribution_id == contribution_id)
                .values(resolution=None, resolved_at=None, resolved_by_account_id=None)
            )
            cleanup.execute(
                update(Contribution)
                .where(Contribution.id == contribution_id)
                .values(hidden_at=None)
            )
