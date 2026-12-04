"""Trainer invitations (spec feature 3): invite by email, profile options, accept once."""

import hashlib
import logging
import threading
from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, select, update
from sqlalchemy.orm import Session

from app.admin_users import invitations_service
from app.admin_users.models import TrainerInvitation
from app.auth.models import Account, AccountRole
from app.auth.policies import CurrentAccount
from app.auth.schemas import Role
from app.contact.mailer import MailUnavailableError, MemoryMailer
from app.core import clock
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.trainers.models import Trainer
from tests.conftest import FROZEN_NOW, AppFactory, client_for, make_settings, with_csrf

INVITE = "/api/admin/trainer-invitations"
PROFILES = "/api/admin/trainer-profiles"
ACCEPT = "/api/trainer-invitations/accept"
BUCKETS = ("sign-in", "sign-in-email", "sign-up", "admin-invite", "invite-accept")
NEW_EMAIL = "new.person@tadrij.example"


def _clear_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""
    _clear_buckets(engine)
    yield None
    _clear_buckets(engine)


def _sign_in(client: TestClient, who: str) -> TestClient:
    response = client.post(
        "/api/auth/sign-in",
        json={"email": f"{who}@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert response.status_code == 200, response.text
    return with_csrf(client)


def _sign_up(app: FastAPI, email: str) -> TestClient:
    """A new account through sign-up, signed in."""
    client = client_for(app)
    response = client.post(
        "/api/auth/sign-up",
        json={"display_name": "Invited Person", "email": email, "password": "a-long-password-1"},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert response.status_code == 201, response.text
    return with_csrf(client)


@pytest.fixture
def app(app_factory: AppFactory) -> FastAPI:
    return app_factory()


@pytest.fixture
def admin(app: FastAPI) -> TestClient:
    return _sign_in(client_for(app), "muna")


def _mailer(app: FastAPI) -> MemoryMailer:
    mailer = app.state.mailer
    assert isinstance(mailer, MemoryMailer)
    return mailer


def _token_from_mail(app: FastAPI, index: int = -1) -> str:
    body = str(_mailer(app).sent[index].get_content())
    link = next(line for line in body.splitlines() if "/invite/" in line)
    return link.rsplit("/invite/", 1)[1]


def _invite(
    admin: TestClient, email: str = NEW_EMAIL, slug: str | None = None
) -> "tuple[int, dict[str, object]]":
    response = admin.post(INVITE, json={"email": email, "trainer_slug": slug})
    return response.status_code, response.json()


def _pending(db: Session, email: str) -> list[TrainerInvitation]:
    return list(
        db.scalars(
            select(TrainerInvitation).where(
                TrainerInvitation.email == email, TrainerInvitation.accepted_at.is_(None)
            )
        )
    )


def test_inviting_mails_the_link_and_stores_only_the_hash(
    app: FastAPI, admin: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        response = admin.post(
            INVITE, json={"email": "New.Person@Tadrij.example", "trainer_slug": None}
        )
    assert response.status_code == 201
    expires = clock.now() + timedelta(days=14)
    body = response.json()
    assert body["email"] == NEW_EMAIL and body["trainer"] is None
    assert datetime.fromisoformat(body["expires_at"]) == expires
    [message] = _mailer(app).sent
    token = _token_from_mail(app)
    assert message["To"] == NEW_EMAIL
    text = message.get_content()
    assert f"{get_settings().public_base_url}/invite/{token}" in text
    assert "2026-11-03" in text and "تمت دعوتك" in text and "You have been invited" in text
    [row] = _pending(db_session, NEW_EMAIL)
    assert row.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert len(token) >= 43
    assert token not in response.text and NEW_EMAIL not in " ".join(
        r.getMessage() for r in caplog.records
    )
    assert token not in " ".join(r.getMessage() for r in caplog.records)


def test_inviting_again_replaces_the_pending_invitation(
    app: FastAPI, admin: TestClient, db_session: Session
) -> None:
    _invite(admin)
    first = _token_from_mail(app)
    _invite(admin)
    second = _token_from_mail(app)
    assert first != second and len(_mailer(app).sent) == 2
    [row] = _pending(db_session, NEW_EMAIL)
    assert row.token_hash == invitations_service.hash_token(second)
    signed_up = _sign_up(app, NEW_EMAIL)
    assert signed_up.post(ACCEPT, json={"token": first}).status_code == 404


def test_invitation_rules_name_their_error(admin: TestClient) -> None:
    status, body = _invite(admin, "layla@tadrij.example")
    assert (status, body["code"]) == (409, "already_trainer")
    status, body = _invite(admin, slug="nobody")
    assert (status, body["code"]) == (404, "trainer_not_found")
    status, body = _invite(admin, slug="layla-haddad")
    assert (status, body["code"]) == (409, "trainer_profile_taken")
    status, body = _invite(admin, slug="yousef-ali")
    assert status == 201
    assert body["trainer"]["slug"] == "yousef-ali"  # type: ignore[index]
    assert set(body["trainer"]) == {"slug", "name"}  # type: ignore[call-overload]


def test_a_mail_failure_stores_nothing(
    app: FastAPI, admin: TestClient, db_session: Session
) -> None:
    class Failing:
        def send(self, message: object) -> None:
            raise MailUnavailableError

    app.state.mailer = Failing()
    status, body = _invite(admin)
    assert (status, body["code"]) == (503, "mail_unavailable")
    assert _pending(db_session, NEW_EMAIL) == []


@pytest.mark.parametrize(
    ("body", "field", "reason"),
    [
        ({"trainer_slug": None}, "email", "missing"),
        ({"email": ""}, "email", "too_short"),
        ({"email": "a" * 250 + "@b.co"}, "email", "too_long"),
        ({"email": "no-at-sign"}, "email", "invalid_format"),
        ({"email": "a b@tadrij.example"}, "email", "invalid_format"),
        ({"email": "a@tadrij.example\r\nBcc: x@y.zz"}, "email", "invalid_format"),
        ({"email": NEW_EMAIL, "trainer_slug": "Bad Slug"}, "trainer_slug", "invalid_format"),
    ],
)
def test_invite_validation(
    admin: TestClient, body: dict[str, object], field: str, reason: str
) -> None:
    response = admin.post(INVITE, json=body)
    assert response.status_code == 422
    assert response.json()["fields"][field] == reason


def test_an_extra_field_is_refused(admin: TestClient) -> None:
    response = admin.post(INVITE, json={"email": NEW_EMAIL, "role": "admin"})
    assert response.status_code == 422


def test_profile_options_are_unlinked_profiles_paginated(
    admin: TestClient, db_session: Session
) -> None:
    response = admin.get(PROFILES)
    assert response.status_code == 200
    page = response.json()
    assert [item["slug"] for item in page["items"]] == ["yousef-ali", "reem-zoubi", "rami-zayed"]
    assert page["total"] == 3 and set(page["items"][0]) == {"slug", "name"}
    second = admin.get(PROFILES, params={"limit": 1, "offset": 1}).json()
    assert [item["slug"] for item in second["items"]] == ["reem-zoubi"]
    assert second["total"] == 3
    for params in ({"limit": 0}, {"limit": 101}, {"offset": 10001}):
        assert admin.get(PROFILES, params=params).status_code == 422


def test_profile_options_query_count_is_fixed(admin: TestClient, db_session: Session) -> None:
    def count() -> int:
        seen: list[str] = []
        engine = admin.app.state.engine  # type: ignore[attr-defined]

        def record(*args: object) -> None:
            seen.append("q")

        event.listen(engine, "before_cursor_execute", record)
        try:
            admin.get(PROFILES, params={"limit": 100})
        finally:
            event.remove(engine, "before_cursor_execute", record)
        return len(seen)

    few = count()
    template = db_session.scalars(select(Trainer).where(Trainer.slug == "reem-zoubi")).one()
    for number in range(20):
        db_session.add(
            Trainer(
                slug=f"extra-{number}",
                name_ar=template.name_ar,
                name_en=template.name_en,
                created_at=template.created_at,
                role_ar=template.role_ar,
                role_en=template.role_en,
                field_id=template.field_id,
            )
        )
    db_session.flush()
    assert count() == few


def test_the_invitee_accepts_once_and_becomes_a_trainer(
    app: FastAPI, admin: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    _invite(admin, slug="yousef-ali")
    token = _token_from_mail(app)
    invitee = _sign_up(app, NEW_EMAIL)
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        response = invitee.post(ACCEPT, json={"token": token})
    assert (response.status_code, response.json()) == (
        200,
        {"status": "accepted", "profile_linked": True},
    )
    account_id = db_session.scalars(select(Account.id).where(Account.email == NEW_EMAIL)).one()
    roles = set(
        db_session.scalars(select(AccountRole.role).where(AccountRole.account_id == account_id))
    )
    assert roles == {"trainer"}
    assert (
        db_session.scalars(select(Trainer.user_id).where(Trainer.slug == "yousef-ali")).one()
        == account_id
    )
    assert _pending(db_session, NEW_EMAIL) == []
    lines = [
        r.getMessage() for r in caplog.records if r.getMessage().startswith("admin.invitation_acc")
    ]
    assert len(lines) == 1 and lines[0].startswith("admin.invitation_accepted invitation_id=")
    assert NEW_EMAIL not in lines[0] and token not in lines[0]
    again = invitee.post(ACCEPT, json={"token": token})
    assert (again.status_code, again.json()["code"]) == (404, "invitation_not_found")


def test_a_profile_taken_meanwhile_is_not_linked(
    app: FastAPI, admin: TestClient, db_session: Session
) -> None:
    _invite(admin, slug="reem-zoubi")
    token = _token_from_mail(app)
    muna = db_session.scalars(
        select(Account.id).where(Account.email == "muna@tadrij.example")
    ).one()
    db_session.execute(update(Trainer).where(Trainer.slug == "reem-zoubi").values(user_id=muna))
    invitee = _sign_up(app, NEW_EMAIL)
    response = invitee.post(ACCEPT, json={"token": token})
    assert response.json() == {"status": "accepted", "profile_linked": False}
    assert (
        db_session.scalars(select(Trainer.user_id).where(Trainer.slug == "reem-zoubi")).one()
        == muna
    )


def test_another_account_cannot_accept_and_nothing_changes(
    app: FastAPI, admin: TestClient, db_session: Session
) -> None:
    _invite(admin)
    token = _token_from_mail(app)
    other = _sign_in(client_for(app), "nour")
    response = other.post(ACCEPT, json={"token": token})
    assert (response.status_code, response.json()["code"]) == (403, "invitation_wrong_account")
    assert NEW_EMAIL not in response.text and "nour@" not in response.text
    assert len(_pending(db_session, NEW_EMAIL)) == 1
    assert "trainer" not in {
        row
        for row in db_session.scalars(
            select(AccountRole.role).join(Account).where(Account.email == "nour@tadrij.example")
        )
    }


def test_the_invitation_expires_at_its_instant(
    app: FastAPI, admin: TestClient, db_session: Session
) -> None:
    now = clock.now()
    _invite(admin)
    token = _token_from_mail(app)
    invitee = _sign_up(app, NEW_EMAIL)
    [row] = _pending(db_session, NEW_EMAIL)
    row.created_at = now - timedelta(days=14)
    row.expires_at = now
    db_session.flush()
    response = invitee.post(ACCEPT, json={"token": token})
    assert (response.status_code, response.json()["code"]) == (410, "invitation_expired")
    row.expires_at = now + timedelta(seconds=1)
    db_session.flush()
    assert invitee.post(ACCEPT, json={"token": token}).status_code == 200


def test_unknown_and_malformed_tokens(app: FastAPI) -> None:
    invitee = _sign_up(app, NEW_EMAIL)
    unknown = invitee.post(ACCEPT, json={"token": "x" * 43})
    assert (unknown.status_code, unknown.json()["code"]) == (404, "invitation_not_found")
    for token in ("x" * 129, "bad token!", ""):
        assert invitee.post(ACCEPT, json={"token": token}).status_code == 422
    assert invitee.post(ACCEPT, json={"token": "x" * 43, "extra": 1}).status_code == 422


def test_the_seeded_demo_invitation_is_accepted_by_its_invitee(
    app: FastAPI, db_session: Session
) -> None:
    token = get_settings().demo_invitation_token
    stored = db_session.scalars(
        select(TrainerInvitation).where(TrainerInvitation.email == "invitee@tadrij.example")
    ).one()
    assert (
        stored.token_hash == hashlib.sha256(token.encode()).hexdigest()
        and token not in stored.token_hash
    )
    assert stored.expires_at == datetime.fromisoformat(FROZEN_NOW) + timedelta(days=14)
    invitee = _sign_up(app, "invitee@tadrij.example")
    assert invitee.post(ACCEPT, json={"token": token}).status_code == 200


def test_access_and_csrf(app_factory: AppFactory) -> None:
    body = {"email": NEW_EMAIL}
    accept = {"token": "x" * 43}
    app = app_factory()
    anonymous = with_csrf(client_for(app))
    for method, url, payload in (
        ("post", INVITE, body),
        ("get", PROFILES, None),
        ("post", ACCEPT, accept),
    ):
        response = getattr(anonymous, method)(url, **({"json": payload} if payload else {}))
        assert (response.status_code, response.json()["code"]) == (401, "not_signed_in")
    for who in ("nour", "layla"):
        other = _sign_in(client_for(app), who)
        for response in (other.post(INVITE, json=body), other.get(PROFILES)):
            assert (response.status_code, response.json()["code"]) == (403, "forbidden")
    admin = _sign_in(client_for(app), "muna")
    del admin.headers["X-CSRF-Token"]
    for response in (admin.post(INVITE, json=body), admin.post(ACCEPT, json=accept)):
        assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_both_write_routes_are_rate_limited(app: FastAPI) -> None:
    accept = {"token": "x" * 43}
    limited = _sign_in(client_for(app), "muna")
    codes = [limited.post(ACCEPT, json=accept).status_code for _ in range(11)]
    assert codes[:10] == [404] * 10 and codes[10] == 429
    codes = [
        limited.post(INVITE, json={"email": "layla@tadrij.example"}).status_code for _ in range(11)
    ]
    assert codes[:10] == [409] * 10 and codes[10] == 429


def test_two_racing_accepts_leave_one(engine: Engine) -> None:
    """Real concurrent sessions: the second accept waits on the row lock and then gets 404."""
    settings = make_settings()
    now = clock.now()
    with Session(engine) as db, db.begin():
        account = Account(
            email="racer@tadrij.example", display_name="Racer", password_hash="x", created_at=now
        )
        db.add(account)
        db.flush()
        account_id = account.id
        db.add(
            TrainerInvitation(
                email="racer@tadrij.example",
                token_hash=invitations_service.hash_token("r" * 43),
                created_at=now,
                expires_at=now + timedelta(days=14),
            )
        )
    del settings
    caller = CurrentAccount(id=account_id, display_name="Racer", roles=frozenset())
    first, second = Session(engine), Session(engine)
    outcome: list[str] = []

    def second_accepts() -> None:
        try:
            invitations_service.accept(second, caller, "r" * 43)
            second.commit()
            outcome.append("accepted")
        except ApiError as refused:
            second.rollback()
            outcome.append(refused.code)

    try:
        invitations_service.accept(first, caller, "r" * 43)
        thread = threading.Thread(target=second_accepts)
        thread.start()
        thread.join(timeout=0.7)
        assert thread.is_alive(), "the second accept must wait for the first one's row lock"
        first.commit()
        thread.join(timeout=5)
        assert outcome == ["invitation_not_found"]
        with Session(engine) as check:
            granted = check.scalar(
                select(func.count())
                .select_from(AccountRole)
                .where(AccountRole.account_id == account_id, AccountRole.role == Role.trainer.value)
            )
        assert granted == 1
    finally:
        first.rollback()
        second.rollback()
        first.close()
        second.close()
        with Session(engine) as cleanup, cleanup.begin():
            cleanup.execute(
                delete(TrainerInvitation).where(TrainerInvitation.email == "racer@tadrij.example")
            )
            cleanup.execute(delete(Account).where(Account.id == account_id))
