"""Owner overview API (roadmap item 14, feature `path-overview`): the O01 numbers and access.

The frozen day is 2026-10-20 17:00 Amman. `scenario` rebuilds the eight students of the
design on `web-development` (the demo seed adds none of them: it adds no accounts).
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, insert, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.live.models import LiveRegistration, LiveSession
from app.my_roadmap.models import LevelCompletion
from app.onboarding.models import PathTarget
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, with_csrf

WEB = "web-development"
DATA = "data-analysis"
NOW = datetime.fromisoformat("2026-10-20T17:00:00+03:00")
ERROR_KEYS = {"code", "message", "fields"}


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> None:
    """Sign-in throttle counters commit on their own connection; clear them first."""
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter))


@pytest.fixture
def sign_in(app_factory: AppFactory) -> Callable[[str | None], TestClient]:
    """A client of the app, signed in as the demo person (None stays a visitor)."""
    app = app_factory()

    def make(who: str | None) -> TestClient:
        client = with_csrf(client_for(app))
        if who is not None:
            response = client.post(
                "/api/auth/sign-in",
                json={
                    "email": f"{who}@tadrij.example",
                    "password": get_settings().demo_account_password,
                },
            )
            assert response.status_code == 200, response.text
            with_csrf(client)
        return client

    return make


def _at(day: str) -> datetime:
    """18:00 Amman on `day` (ISO date)."""
    return datetime.fromisoformat(f"{day}T18:00:00+03:00")


def _idle(days: int) -> datetime:
    """18:00 Amman, `days` before the frozen day."""
    return _at("2026-10-20") - timedelta(days=days)


@dataclass(frozen=True)
class Person:
    """One scenario student: email, join day, target, levels finished and days idle."""

    email: str
    name: str
    joined: str | None
    target: int
    finished: tuple[tuple[str, int], ...]
    idle: int


SCENARIO = (
    Person("hiba@tadrij.example", "هبة", "2026-08-01", 2,
           (("html", 1), ("html", 2), ("javascript", 1)), 19),
    Person("ahmad@tadrij.example", "أحمد", None, 2,
           (("html", 1), ("html", 2), ("javascript", 1), ("javascript", 2), ("git", 1)), 14),
    Person("sameer@tadrij.example", "سامر", "2026-07-01", 1,
           (("html", 1), ("javascript", 1), ("git", 1)), 12),
    Person("rana@tadrij.example", "رنا", "2026-09-01", 3, (("html", 1), ("javascript", 1)), 10),
    Person("nour@tadrij.example", "نور", None, 2,
           (("html", 1), ("html", 2), ("javascript", 1)), 2),
    Person("yousef@tadrij.example", "يوسف", "2026-04-01", 1,
           (("html", 1), ("javascript", 1), ("git", 1), ("react", 1), ("projects", 1),
            ("deployment", 1)), 1),
    Person("khalid@tadrij.example", "خالد", "2026-10-17", 1, (("html", 1),), 3),
    Person("reem@tadrij.example", "ريم", "2026-08-01", 2,
           (("html", 1), ("javascript", 1), ("git", 1)), 2),
)  # fmt: skip


def _account(db: Session, email: str, name: str, joined: str | None = None) -> int:
    """The id of the account with this email, created when missing (never signs in)."""
    found = db.scalar(select(Account.id).where(Account.email == email))
    if found is not None:
        return found
    created = _at(joined or "2026-09-01")
    return db.scalars(
        insert(Account)
        .values(email=email, display_name=name, password_hash="x", created_at=created)
        .returning(Account.id)
    ).one()


def _topic_ids(db: Session, path_slug: str) -> dict[str, int]:
    return dict(
        db.execute(
            select(Topic.slug, Topic.id)
            .join(Path, Path.id == Topic.path_id)
            .where(Path.slug == path_slug)
        ).all()
    )


def _path_id(db: Session, slug: str) -> int:
    return db.scalars(select(Path.id).where(Path.slug == slug)).one()


def _clear_students(db: Session, path_slug: str) -> None:
    """Remove every target and completion of the path (the demo seed's students)."""
    topics = list(_topic_ids(db, path_slug).values())
    db.execute(delete(LevelCompletion).where(LevelCompletion.topic_id.in_(topics)))
    db.execute(delete(PathTarget).where(PathTarget.path_id == _path_id(db, path_slug)))


def _complete(
    db: Session, account: int, path_slug: str, finished: list[tuple[str, int, datetime]]
) -> None:
    topics = _topic_ids(db, path_slug)
    for slug, depth, at in finished:
        db.execute(
            insert(LevelCompletion).values(
                account_id=account, topic_id=topics[slug], depth=depth, completed_at=at
            )
        )


def _add_person(db: Session, person: Person) -> int:
    """Insert a scenario student: levels one day apart, the last one `idle` days ago."""
    account = _account(db, person.email, person.name, person.joined)
    last = _idle(person.idle)
    count = len(person.finished)
    _complete(
        db,
        account,
        WEB,
        [(s, d, last - timedelta(days=count - 1 - i)) for i, (s, d) in enumerate(person.finished)],
    )
    db.execute(
        insert(PathTarget).values(
            account_id=account, path_id=_path_id(db, WEB), depth=person.target, updated_at=last
        )
    )
    return account


@pytest.fixture
def scenario(db_session: Session) -> Session:
    """The design's eight students on web-development."""
    _clear_students(db_session, WEB)
    for person in SCENARIO:
        _add_person(db_session, person)
    db_session.flush()
    return db_session


def _overview(client: TestClient, slug: str = WEB, query: str = "") -> dict[str, object]:
    response = client.get(f"/api/owner/paths/{slug}/overview{query}")
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


@pytest.mark.usefixtures("scenario")
def test_the_kpis_of_the_design_students(sign_in: Callable[[str | None], TestClient]) -> None:
    kpis = _overview(sign_in("layla"))["kpis"]
    assert isinstance(kpis, dict)
    assert kpis["students"]["value"] == 8
    assert kpis["students"]["change"] == 2  # khalid and ahmad joined inside 30 days
    assert (kpis["active"]["value"], kpis["active"]["change"]) == (4, 50)
    assert kpis["active"]["change_kind"] == "share"
    assert kpis["first_topic"]["value"] == 100
    assert kpis["first_topic"]["change_kind"] == "points"
    last_30 = sum(
        1
        for p in SCENARIO
        for i in range(len(p.finished))
        if _idle(p.idle) - timedelta(days=len(p.finished) - 1 - i) >= _at("2026-09-20")
    )
    assert kpis["levels_finished"]["value"] == last_30
    assert kpis["levels_finished"]["change"] is None  # nothing finished in the window before


@pytest.mark.usefixtures("scenario")
@pytest.mark.parametrize(("days", "points"), [(7, 7), (30, 30), (90, 30)])
def test_every_series_has_the_points_of_the_period(
    sign_in: Callable[[str | None], TestClient], days: int, points: int
) -> None:
    body = _overview(sign_in("layla"), query=f"?days={days}")
    assert body["days"] == days
    kpis = body["kpis"]
    assert isinstance(kpis, dict)
    assert {len(kpi["series"]) for kpi in kpis.values()} == {points}


@pytest.mark.usefixtures("scenario")
def test_first_topic_change_is_points_against_the_window_start(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    first_topic = _overview(sign_in("layla"))["kpis"]["first_topic"]  # type: ignore[index]
    assert first_topic["change"] == 100  # nobody had finished html Essentials by 21 Sep


@pytest.mark.usefixtures("no_seeded_targets")
def test_an_empty_path_has_zero_counts_and_no_change(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    body = _overview(sign_in("sara"), DATA)
    kpis = body["kpis"]
    assert isinstance(kpis, dict)
    assert (kpis["students"]["value"], kpis["levels_finished"]["value"]) == (0, 0)
    assert kpis["first_topic"]["change"] is None
    assert [(a["kind"], a["count"]) for a in body["attention"]] == [  # type: ignore[attr-defined]
        ("levels_to_update", 0),
        ("students_stalled", 0),
    ]
    assert body["at_risk"] == {"total": 0, "items": []}
    assert body["next_session"] is None or body["next_session"]["slug"]  # type: ignore[index]


@pytest.mark.usefixtures("scenario")
def test_levels_finished_change_is_a_percent_against_the_previous_window(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    kpi = _overview(sign_in("layla"), query="?days=7")["kpis"]["levels_finished"]  # type: ignore[index]
    dates = [
        _idle(p.idle) - timedelta(days=len(p.finished) - 1 - i)
        for p in SCENARIO
        for i in range(len(p.finished))
    ]
    now = sum(1 for d in dates if d >= _at("2026-10-14"))
    before = sum(1 for d in dates if _at("2026-10-07") <= d < _at("2026-10-14"))
    assert kpi["value"] == now
    assert kpi["change"] == (200 * (now - before) + before) // (2 * before)


@pytest.mark.usefixtures("scenario")
def test_attention_counts_stalled_students_and_levels_to_update(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    attention = {a["kind"]: a for a in _overview(sign_in("layla"))["attention"]}  # type: ignore[attr-defined]
    assert set(attention) == {"levels_to_update", "students_stalled"}
    assert attention["students_stalled"]["count"] == 4
    assert attention["students_stalled"]["detail"] is None
    # html: 8 started, 3 finished Practitioner (38%): the first level to update.
    detail = attention["levels_to_update"]["detail"]
    assert (detail["topic"]["slug"], detail["depth"], detail["rate"]) == ("html", 2, 38)
    assert attention["levels_to_update"]["count"] >= 1


@pytest.mark.usefixtures("scenario")
def test_health_lists_the_nine_topic_stops_in_route_order(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    health = _overview(sign_in("layla"))["health"]
    assert isinstance(health, list)
    assert [h["slug"] for h in health] == [
        "html", "javascript", "git", "react", "node", "projects", "databases", "deployment", "apis",
    ]  # fmt: skip
    html = health[0]
    assert html["started"] == 8
    assert [(lv["depth"], lv["offered"]) for lv in html["levels"]] == [
        (1, True),
        (2, True),
        (3, True),
    ]
    git = health[2]  # one level written
    assert [(lv["offered"], lv["share"]) for lv in git["levels"][1:]] == [(False, None)] * 2
    assert (git["started"], git["levels"][0]["share"]) == (4, 100)


def _bulk_students(db: Session, count: int, tag: str) -> list[int]:
    """`count` plain accounts, created in one statement."""
    db.execute(
        insert(Account),
        [
            {
                "email": f"{tag}{i}@tadrij.example",
                "display_name": f"{tag} {i}",
                "password_hash": "x",
                "created_at": _at("2026-09-01"),
            }
            for i in range(count)
        ],
    )
    return list(db.scalars(select(Account.id).where(Account.email.like(f"{tag}%@tadrij.example"))))


def _excel(db: Session, started: int, practitioner: int) -> None:
    """On data-analysis: `started` students finished excel 1, the first `practitioner` also 2."""
    for index, account in enumerate(_bulk_students(db, started, "excel")):
        levels = [("excel", 1, _idle(3))]
        if index < practitioner:
            levels.append(("excel", 2, _idle(2)))
        _complete(db, account, DATA, levels)
    db.flush()


@pytest.mark.parametrize(
    ("started", "practitioner", "state", "levels_to_update"),
    [
        (2, 0, "no_data", 0),  # 2 started is not enough data
        (3, 1, "good", 1),  # 3 started is judged; 1 of 3 continue: update
        (4, 2, "good", 0),  # exactly half continue: not counted
        (3, 0, "good", 1),
    ],
)
def test_a_stop_needs_three_students_and_a_level_loses_under_half(
    sign_in: Callable[[str | None], TestClient],
    db_session: Session,
    started: int,
    practitioner: int,
    state: str,
    levels_to_update: int,
) -> None:
    _excel(db_session, started, practitioner)
    body = _overview(sign_in("sara"), DATA)
    excel = body["health"][0]  # type: ignore[index]
    assert (excel["slug"], excel["started"], excel["state"]) == ("excel", started, state)
    counts = {a["kind"]: a["count"] for a in body["attention"]}  # type: ignore[attr-defined]
    assert counts["levels_to_update"] == levels_to_update


@pytest.mark.parametrize(
    ("finished", "state"), [(70, "good"), (69, "watch"), (50, "watch"), (49, "bad")]
)
def test_the_essentials_share_sets_the_band(
    sign_in: Callable[[str | None], TestClient], db_session: Session, finished: int, state: str
) -> None:
    accounts = _bulk_students(db_session, 100, "band")
    # Everyone started Practitioner... but only `finished` of them finished Essentials.
    _complete(db_session, accounts[0], DATA, [("excel", 1, _idle(1))])
    topics = _topic_ids(db_session, DATA)
    rows = [
        {"account_id": a, "topic_id": topics["excel"], "depth": 2, "completed_at": _idle(1)}
        for a in accounts[finished:]
    ]
    rows += [
        {"account_id": a, "topic_id": topics["excel"], "depth": 1, "completed_at": _idle(1)}
        for a in accounts[1:finished]
    ]
    db_session.execute(insert(LevelCompletion), rows)
    excel = _overview(sign_in("sara"), DATA)["health"][0]  # type: ignore[index]
    assert (excel["essentials_share"], excel["state"]) == (finished, state)


@pytest.mark.usefixtures("scenario")
def test_the_hint_follows_the_rules(sign_in: Callable[[str | None], TestClient]) -> None:
    health = {h["slug"]: h for h in _overview(sign_in("layla"))["health"]}  # type: ignore[attr-defined]
    assert health["html"]["hint"] == {"code": "weak_level", "depth": 2, "rate": 38}
    assert health["apis"]["hint"] == {"code": "no_data", "depth": None, "rate": None}
    assert health["apis"]["state"] == "no_data"


@pytest.mark.usefixtures("scenario")
def test_students_who_may_stop_soon_are_listed_longest_idle_first(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    at_risk = _overview(sign_in("layla"))["at_risk"]
    assert isinstance(at_risk, dict)
    assert at_risk["total"] == 4
    assert [(i["name"].split()[0], i["days_inactive"]) for i in at_risk["items"]] == [
        ("هبة", 19),
        ("أحمد", 14),
        ("سامر", 12),
        ("رنا", 10),
    ]
    first = at_risk["items"][0]
    assert (first["last_finished"]["topic"]["slug"], first["last_finished"]["depth"]) == (
        "javascript",
        1,
    )


def test_nine_days_idle_is_not_stalled_ten_is_and_a_finished_student_never_is(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    _clear_students(db_session, WEB)
    nine, ten, done = _bulk_students(db_session, 3, "idle")
    _complete(db_session, nine, WEB, [("html", 1, _idle(9))])
    _complete(db_session, ten, WEB, [("html", 1, _idle(10))])
    topics = _topic_ids(db_session, WEB)
    _complete(db_session, done, WEB, [(slug, 1, _idle(15)) for slug in topics])
    db_session.execute(
        insert(PathTarget).values(account_id=done, path_id=_path_id(db_session, WEB), depth=1,
                                  updated_at=_idle(15))
    )  # fmt: skip
    at_risk = _overview(sign_in("layla"))["at_risk"]
    assert isinstance(at_risk, dict)
    assert [(i["student_id"], i["days_inactive"]) for i in at_risk["items"]] == [(ten, 10)]


def _clear_sessions(db: Session) -> None:
    db.execute(delete(LiveSession))


def _trainer_id(db: Session, slug: str) -> int:
    return db.scalars(select(Trainer.id).where(Trainer.slug == slug)).one()


def _session(
    db: Session, slug: str, trainer: str, path: str, starts: datetime, recording: str | None = None
) -> int:
    return db.scalars(
        insert(LiveSession)
        .values(
            slug=slug, title_ar="جلسة", title_en=slug, starts_at=starts, duration_minutes=60,
            platform="zoom", join_url="https://zoom.example/j/1",
            trainer_id=_trainer_id(db, trainer), path_id=_path_id(db, path),
            recording_url=recording, created_at=NOW, updated_at=NOW,
        )
        .returning(LiveSession.id)
    ).one()  # fmt: skip


def test_the_next_session_is_the_owners_earliest_upcoming_one_with_registrations(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    _clear_sessions(db_session)
    _session(db_session, "later", "layla-haddad", WEB, NOW + timedelta(days=5))
    soon = _session(db_session, "soon", "layla-haddad", WEB, NOW + timedelta(days=2))
    _session(db_session, "sara-earlier", "sara-mansour", WEB, NOW + timedelta(days=1))
    _session(db_session, "other-path", "layla-haddad", DATA, NOW + timedelta(hours=3))
    for account in _bulk_students(db_session, 3, "reg"):
        db_session.execute(
            insert(LiveRegistration).values(session_id=soon, account_id=account, created_at=NOW)
        )
    card = _overview(sign_in("layla"))["next_session"]
    assert isinstance(card, dict)
    assert (card["slug"], card["registered"], card["platform"]) == ("soon", 3, "zoom")
    assert card["linked_topic"] is None
    assert card["needs_recording"] is False


def test_without_an_upcoming_session_there_is_none_and_a_past_one_asks_for_its_recording(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    _clear_sessions(db_session)
    _session(db_session, "old-recorded", "layla-haddad", WEB, NOW - timedelta(days=9),
             "https://www.youtube-nocookie.com/embed/x")  # fmt: skip
    _session(db_session, "old", "layla-haddad", WEB, NOW - timedelta(days=3))
    _session(db_session, "saras", "sara-mansour", WEB, NOW - timedelta(days=1))
    body = _overview(sign_in("layla"))
    assert body["next_session"] is None
    ended = body["recent_ended_without_recording"]
    assert isinstance(ended, dict)
    assert ended["slug"] == "old"


@pytest.mark.parametrize("days", ["14", "0", "abc", "-7", ""])
def test_a_bad_period_is_a_422_envelope(
    sign_in: Callable[[str | None], TestClient], days: str
) -> None:
    response = sign_in("layla").get(f"/api/owner/paths/{WEB}/overview?days={days}")
    assert response.status_code == 422
    assert set(response.json()) == ERROR_KEYS


def test_who_may_open_which_overview(sign_in: Callable[[str | None], TestClient]) -> None:
    assert sign_in("layla").get(f"/api/owner/paths/{WEB}/overview").status_code == 200
    assert sign_in("muna").get(f"/api/owner/paths/{WEB}/overview").status_code == 200
    assert sign_in("sara").get(f"/api/owner/paths/{DATA}/overview").status_code == 200
    assert sign_in("nour").get(f"/api/owner/paths/{WEB}/overview").status_code == 403
    assert sign_in(None).get(f"/api/owner/paths/{WEB}/overview").status_code == 401
    other = sign_in("layla").get(f"/api/owner/paths/{DATA}/overview")
    unknown = sign_in("layla").get("/api/owner/paths/no-such-path/overview")
    assert other.status_code == unknown.status_code == 403
    assert other.json() == unknown.json()
    missing = sign_in("muna").get("/api/owner/paths/no-such-path/overview")
    assert (missing.status_code, missing.json()["code"]) == (404, "path_not_found")


@pytest.mark.usefixtures("no_seeded_targets")
@pytest.mark.usefixtures("scenario")
def test_another_owner_sees_none_of_these_students(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    kpis = _overview(sign_in("sara"), DATA)["kpis"]
    assert kpis["students"]["value"] == 0  # type: ignore[index]


@pytest.mark.usefixtures("scenario")
def test_no_response_field_reveals_an_account_beyond_the_name(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    text = json.dumps(_overview(sign_in("layla")))
    assert "@" not in text
    assert "password" not in text
    assert "email" not in text


def test_a_new_completion_shows_in_the_next_response(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    first = _overview(layla)["kpis"]["levels_finished"]["value"]  # type: ignore[index]
    account = _bulk_students(db_session, 1, "fresh")[0]
    _complete(db_session, account, WEB, [("html", 1, _idle(0) - timedelta(hours=2))])
    assert _overview(layla)["kpis"]["levels_finished"]["value"] == first + 1  # type: ignore[index]


def _statements_for(db: Session, call: Callable[[], object]) -> int:
    """How many SELECT statements `call` runs on the test connection."""
    seen: list[object] = []

    def record(*args: object) -> None:
        if str(args[2]).lstrip().startswith("SELECT"):
            seen.append(args[2])

    bind = db.get_bind()
    event.listen(bind, "before_cursor_execute", record)
    try:
        call()
    finally:
        event.remove(bind, "before_cursor_execute", record)
    return len(seen)


def test_the_overview_costs_the_same_statements_for_few_and_many_students_and_topics(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    _overview(layla)
    _overview(layla)  # warm caches
    few = _statements_for(db_session, lambda: _overview(layla))
    crowd = _bulk_students(db_session, 50, "crowd")
    path_id = _path_id(db_session, WEB)
    for step in range(100, 105):
        db_session.execute(
            insert(Topic).values(path_id=path_id, slug=f"extra-{step}", kind="topic",
                                 title_ar="موضوع", title_en="Topic", short_title_ar="م",
                                 short_title_en="T", step=step, step_position=1)
        )  # fmt: skip
    topics = _topic_ids(db_session, WEB)
    rows = [
        {"account_id": a, "topic_id": topics[f"extra-{100 + i % 5}"], "depth": 1,
         "completed_at": _idle(i % 20)}
        for i, a in enumerate(crowd)
    ]  # fmt: skip
    db_session.execute(insert(LevelCompletion), rows)
    many = _statements_for(db_session, lambda: _overview(layla))
    assert many == few
    assert _overview(layla)["kpis"]["students"]["value"] >= 50  # type: ignore[index]


def test_the_demo_seed_is_idempotent_and_adds_no_accounts(db_session: Session) -> None:
    from sqlalchemy import func

    from app.owner_overview.seed import seed

    def counts() -> tuple[int | None, int | None, int | None]:
        return tuple(  # type: ignore[return-value]
            db_session.scalar(select(func.count()).select_from(table))
            for table in (Account, LevelCompletion, PathTarget)
        )

    before = counts()
    seed(db_session)
    seed(db_session)
    assert counts() == before


# --- students list and student panel (feature path-students) ---

ORDER = ["هبة", "أحمد", "سامر", "رنا", "خالد", "نور", "ريم", "يوسف"]


def _students(client: TestClient, query: str = "", slug: str = WEB) -> dict[str, Any]:
    response = client.get(f"/api/owner/paths/{slug}/students{query}")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _named(page: dict[str, Any], name: str) -> dict[str, Any]:
    row: dict[str, Any] = next(r for r in page["items"] if r["name"].startswith(name))
    return row


@pytest.mark.usefixtures("scenario")
def test_the_students_are_listed_oldest_activity_first_with_group_counts(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    page = _students(sign_in("layla"))
    assert [r["name"].split()[0] for r in page["items"]] == ORDER
    assert page["total"] == 8
    assert page["counts"] == {"risk": 4, "active": 4, "new": 2, "all": 8}
    assert (_named(page, "أحمد")["flag"], _named(page, "خالد")["flag"]) == ("risk", "new")
    assert _named(page, "نور")["flag"] == "active"
    hiba = _named(page, "هبة")
    assert hiba["last_finished"]["topic"]["slug"] == "javascript"
    assert (hiba["last_finished"]["depth"], hiba["days_inactive"]) == (1, 19)
    assert hiba["last_activity_on"] == "2026-10-01"
    assert hiba["joined_on"] == "2026-08-01"
    assert _named(page, "سامر")["target_depth"] == 1


@pytest.mark.usefixtures("scenario")
def test_the_percent_equals_what_the_student_sees(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    mine = sign_in("nour").get(f"/api/me/paths/{WEB}/progress").json()["percent"]
    assert _named(_students(sign_in("layla")), "نور")["percent"] == mine


@pytest.mark.usefixtures("scenario")
def test_a_student_without_a_completion_sorts_last_and_has_no_last_finished(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    account = _account(db_session, "idle@tadrij.example", "كسول")
    db_session.execute(
        insert(PathTarget).values(
            account_id=account, path_id=_path_id(db_session, WEB), depth=2, updated_at=NOW
        )
    )
    page = _students(sign_in("layla"))
    last = page["items"][-1]
    assert (last["name"], last["last_finished"], last["days_inactive"]) == ("كسول", None, None)
    detail = sign_in("layla").get(f"/api/owner/paths/{WEB}/students/{account}").json()
    assert detail["hint"]["code"] == "not_started"
    assert detail["weeks"] == [0] * 8


@pytest.mark.usefixtures("scenario")
def test_groups_filter_the_list_and_never_the_counts(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    risk = _students(layla, "?group=risk")
    assert [r["name"].split()[0] for r in risk["items"]] == ["هبة", "أحمد", "سامر", "رنا"]
    assert risk["counts"]["all"] == 8
    assert _students(layla, "?group=active")["total"] == 4
    assert _students(layla, "?group=new")["total"] == 2
    assert _students(layla, "?group=risk&q=هبة")["counts"] == risk["counts"]
    assert layla.get(f"/api/owner/paths/{WEB}/students?group=bad").status_code == 422


@pytest.mark.usefixtures("scenario")
def test_search_is_a_literal_case_insensitive_substring_of_the_name(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    account = _account(db_session, "mixed@tadrij.example", "Hiba Q")
    db_session.execute(
        insert(PathTarget).values(
            account_id=account, path_id=_path_id(db_session, WEB), depth=1, updated_at=NOW
        )
    )
    assert [r["name"] for r in _students(layla, "?q=هبة")["items"]] == ["هبة"]
    assert [r["name"] for r in _students(layla, "?q=hIBA")["items"]] == ["Hiba Q"]
    assert _students(layla, "?q=%25")["total"] == 0
    assert _students(layla, "?q=_")["total"] == 0
    assert _students(layla, "?q=%20%20%20")["total"] == 9
    assert layla.get(f"/api/owner/paths/{WEB}/students?q={'a' * 80}").status_code == 200
    assert layla.get(f"/api/owner/paths/{WEB}/students?q={'a' * 81}").status_code == 422


@pytest.mark.usefixtures("scenario")
def test_the_list_is_paged_and_the_window_is_validated(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    page = _students(layla, "?limit=2&offset=2")
    assert [r["name"] for r in page["items"]] == ["سامر", "رنا"]
    assert (page["total"], page["limit"], page["offset"]) == (8, 2, 2)
    for bad in ("limit=0", "limit=101", "offset=10001", "offset=-1"):
        assert layla.get(f"/api/owner/paths/{WEB}/students?{bad}").status_code == 422


@pytest.mark.usefixtures("scenario")
def test_a_student_panel_shows_route_weeks_and_hint(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    page = _students(layla)
    detail = layla.get(f"/api/owner/paths/{WEB}/students/{_named(page, 'هبة')['student_id']}")
    body = detail.json()
    route = [
        "html",
        "javascript",
        "git",
        "react",
        "projects",
        "deployment",
    ]  # unchosen branch left out
    assert [s["slug"] for s in body["stops"]] == route
    states = {s["slug"]: s["state"] for s in body["stops"]}
    assert (states["html"], states["javascript"]) == ("done", "done")
    assert [s["state"] for s in body["stops"]].count("current") == 1
    assert states["git"] == "current"
    assert len(body["weeks"]) == 8 and sum(body["weeks"]) == 3
    assert body["active_weeks"] == sum(1 for w in body["weeks"] if w)
    assert body["hint"] == {
        "code": "stalled",
        "topic": {"slug": "javascript", "title": body["hint"]["topic"]["title"]},
        "depth": 1,
        "days": 19,
    }
    assert body["name"] == "هبة" and body["percent"] == _named(page, "هبة")["percent"]
    khalid = layla.get(
        f"/api/owner/paths/{WEB}/students/{_named(page, 'خالد')['student_id']}"
    ).json()
    assert khalid["hint"]["code"] == "steady" and khalid["hint"]["days"] == 3
    rana = layla.get(f"/api/owner/paths/{WEB}/students/{_named(page, 'رنا')['student_id']}").json()
    assert rana["hint"]["code"] == "stalled"


def test_quiet_and_finished_hints(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    _clear_students(db_session, WEB)
    quiet = _add_person(db_session, Person("q@tadrij.example", "هادئ", None, 1, (("html", 1),), 8))
    topics = [(s, 1) for s in _topic_ids(db_session, WEB)]  # every level 1 of every slug
    done = _account(db_session, "done@tadrij.example", "منجز")
    _complete(db_session, done, WEB, [(s, d, _idle(1)) for s, d in topics])
    db_session.execute(
        insert(PathTarget).values(
            account_id=done, path_id=_path_id(db_session, WEB), depth=1, updated_at=NOW
        )
    )
    layla = sign_in("layla")
    assert layla.get(f"/api/owner/paths/{WEB}/students/{quiet}").json()["hint"]["code"] == "quiet"
    finished = layla.get(f"/api/owner/paths/{WEB}/students/{done}").json()
    assert (finished["percent"], finished["hint"]["code"]) == (100, "finished")
    assert finished["flag"] != "risk"


@pytest.mark.usefixtures("scenario")
def test_a_foreign_or_unknown_student_is_one_404_and_ids_are_bounded(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    muna = db_session.scalars(
        select(Account.id).where(Account.email == "muna@tadrij.example")
    ).one()
    other = _account(db_session, "elsewhere@tadrij.example", "غريب")
    _excel(db_session, 3, 1)
    answers = {
        layla.get(f"/api/owner/paths/{WEB}/students/{i}").text for i in (muna, other, 999999999)
    }
    assert len(answers) == 1
    response = layla.get(f"/api/owner/paths/{WEB}/students/{muna}")
    assert (response.status_code, response.json()["code"]) == (404, "student_not_found")
    for bad in ("0", str(2**63), "-1", "abc"):
        assert layla.get(f"/api/owner/paths/{WEB}/students/{bad}").status_code == 422
    assert layla.get(f"/api/owner/paths/{WEB}/students/{2**63 - 1}").status_code == 404


@pytest.mark.usefixtures("scenario")
def test_who_may_open_the_students(sign_in: Callable[[str | None], TestClient]) -> None:
    for path in ("/students", "/students/1"):
        url = f"/api/owner/paths/{WEB}{path}"
        assert sign_in(None).get(url).status_code == 401
        assert sign_in("nour").get(url).status_code == 403
        assert sign_in("sara").get(url).status_code == 403
    assert sign_in("muna").get(f"/api/owner/paths/{WEB}/students").status_code == 200
    missing = sign_in("muna").get("/api/owner/paths/no-such-path/students")
    assert (missing.status_code, missing.json()["code"]) == (404, "path_not_found")


@pytest.mark.usefixtures("scenario")
def test_no_students_response_reveals_an_account_beyond_the_spec(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    page = _students(layla)
    detail = layla.get(f"/api/owner/paths/{WEB}/students/{page['items'][0]['student_id']}")
    text = json.dumps(page) + detail.text
    for forbidden in ("@", "password", "email", "hash"):
        assert forbidden not in text
    assert set(page["items"][0]) == {
        "student_id", "name", "flag", "last_finished", "target_depth", "percent",
        "last_activity_on", "days_inactive", "joined_on",
    }  # fmt: skip


def test_the_students_cost_the_same_statements_for_one_and_a_hundred(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    _students(layla, "?limit=1")
    few = _statements_for(db_session, lambda: _students(layla, "?limit=1"))
    crowd = _bulk_students(db_session, 120, "crowd")
    topics = _topic_ids(db_session, WEB)
    db_session.execute(
        insert(LevelCompletion),
        [
            {"account_id": a, "topic_id": topics["html"], "depth": 1, "completed_at": _idle(i % 20)}
            for i, a in enumerate(crowd)
        ],
    )
    many = _statements_for(db_session, lambda: _students(layla, "?limit=100"))
    assert many == few
    assert _students(layla, "?limit=100")["total"] >= 120
