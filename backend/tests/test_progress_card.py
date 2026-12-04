"""Opt-in public progress card (spec feature `progress-card`, ADR 0011).

Each test signs up a fresh student, so progress never leaks between tests. A learner and a
visitor use two browsers of the same app, as in production.
"""

import itertools
from collections.abc import Callable, Iterator
from io import BytesIO
from pathlib import Path as FilePath

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, delete, func, select, text
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core.models import RateLimitCounter
from app.progress_share.models import ProgressCard
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf
from tests.seo_support import read_page
from tests.test_courses import _count_statements
from tests.test_roadmaps import _insert_path

pytest_plugins = ["tests.seo_fixtures"]  # fixtures: seo_client, shell_file, advance_clock

WEB = "web-development"
SHARE = f"/api/me/paths/{WEB}/share"
BASE = f"/api/me/paths/{WEB}"
CARDS = "/api/progress-cards"
ORIGIN = "https://tadrij.test"
NOT_FOUND = {
    "code": "card_not_found",
    "message": "This card is not available any more.",
    "fields": {},
}
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email", "og", "account-writes")
_emails = itertools.count(1)


def _clear_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
        )


@pytest.fixture(autouse=True)
def fresh_buckets(engine: Engine) -> Iterator[None]:
    """Rate-limit counters commit on their own connection; start and end without them."""
    _clear_buckets(engine)
    yield
    _clear_buckets(engine)


@pytest.fixture
def app(app_factory: AppFactory, shell_file: FilePath) -> FastAPI:
    """An app whose origin is a test domain and whose shell is the fixture file."""
    return app_factory(web_shell_url=str(shell_file), public_base_url=ORIGIN)


Student = Callable[..., TestClient]


@pytest.fixture
def sign_up(app: FastAPI) -> Student:
    """Sign up a brand-new student with a display name, on a browser of the shared app."""

    def make(display_name: str = "Layla Haddad") -> TestClient:
        browser = with_csrf(client_for(app))
        body = {
            "display_name": display_name,
            "email": f"card-{next(_emails)}@example.test",
            "password": "correct horse battery",
        }
        assert browser.post("/api/auth/sign-up", json=body).status_code == 201
        return browser

    return make


@pytest.fixture
def student(sign_up: Student) -> TestClient:
    return sign_up()


@pytest.fixture
def visitor(app: FastAPI) -> TestClient:
    return client_for(app)


def _complete(student: TestClient, topic: str, depth: str = "essentials") -> None:
    response = student.put(f"{BASE}/topics/{topic}/levels/{depth}")
    assert response.status_code == 200, response.text


def _finish_essentials(student: TestClient) -> None:
    for topic in ("html", "javascript", "git"):
        _complete(student, topic)
    assert student.put(f"{BASE}/forks/fork/choice", json={"topic": "react"}).status_code == 200
    for topic in ("react", "projects", "deployment"):
        _complete(student, topic)


def _finish_practitioner(student: TestClient) -> None:
    for topic in ("html", "javascript", "react", "projects"):  # git and deployment have one level
        _complete(student, topic, "practitioner")


def _share(student: TestClient) -> str:
    """Turn the card on and return its token."""
    response = student.put(SHARE)
    assert response.status_code in (200, 201), response.text
    return str(response.json()["url"]).rsplit("/", 1)[1]


def test_a_card_cannot_be_created_before_a_completed_level(student: TestClient) -> None:
    response = student.put(SHARE)
    assert (response.status_code, response.json()["code"]) == (409, "nothing_to_share")
    assert student.get(SHARE).json()["enabled"] is False


def test_the_first_put_creates_the_card_and_the_second_keeps_its_token(
    student: TestClient,
) -> None:
    _complete(student, "html")
    first = student.put(SHARE)
    assert first.status_code == 201
    assert first.headers["cache-control"] == "no-store"
    body = first.json()
    assert set(body) == {"enabled", "url", "reached_depth", "percent"}
    assert body["enabled"] is True and body["reached_depth"] is None and body["percent"] > 0
    prefix, token = body["url"].rsplit("/", 1)
    assert prefix == f"{ORIGIN}/p" and len(token) == 22
    assert all(c.isalnum() or c in "-_" for c in token)
    second = student.put(SHARE)
    assert (second.status_code, second.json()) == (200, body)


def test_tokens_are_random_per_card(sign_up: Student) -> None:
    tokens = set()
    for _ in range(3):
        learner = sign_up()
        _complete(learner, "html")
        tokens.add(_share(learner))
    assert len(tokens) == 3


def test_the_state_read_shows_the_level_reached_or_the_percent(student: TestClient) -> None:
    assert student.get(SHARE).json() == {
        "enabled": False,
        "url": None,
        "reached_depth": None,
        "percent": 0,
    }
    _complete(student, "html")
    partial = student.get(SHARE).json()
    assert (partial["enabled"], partial["reached_depth"], partial["percent"]) == (False, None, 17)
    _finish_essentials(student)
    assert student.get(SHARE).json()["reached_depth"] == "essentials"
    _finish_practitioner(student)
    body = student.get(SHARE).json()
    assert (body["reached_depth"], body["percent"]) == ("practitioner", 100)


def test_the_percent_follows_the_saved_target(student: TestClient) -> None:
    _finish_essentials(student)
    assert student.put(f"{BASE}/target", json={"depth": "practitioner"}).status_code == 200
    body = student.get(SHARE).json()
    assert (body["reached_depth"], body["percent"]) == ("essentials", 60)


def test_a_path_that_is_not_live_is_a_404_for_the_share_control(
    student: TestClient, db_session: Session
) -> None:
    _insert_path(
        db_session,
        slug="draft-path",
        status="draft",
        owner_id=None,
        audience=None,
        hours_essentials=None,
        hours_practitioner=None,
        hours_mastery=None,
    )
    _insert_path(db_session, slug="soon-path", status="coming_soon")
    for slug in ("unknown", "draft-path", "soon-path", "Bad Slug", "a" * 65):
        for call in (student.get, student.put):
            response = call(f"/api/me/paths/{slug}/share")
            assert (response.status_code, response.json()["code"]) == (404, "path_not_found")


def test_signed_out_and_missing_csrf(app: FastAPI, student: TestClient) -> None:
    anonymous = with_csrf(client_for(app))
    for call in (anonymous.get, anonymous.put, anonymous.delete):
        response = call(SHARE)
        assert (response.status_code, response.json()["code"]) == (401, "not_signed_in")
    bare = client_for(app)
    bare.cookies.update(student.cookies)
    for call in (bare.put, bare.delete):
        response = call(SHARE)
        assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_turning_it_off_ends_the_link_at_once_and_a_new_one_differs(
    student: TestClient, visitor: TestClient
) -> None:
    _complete(student, "html")
    old = _share(student)
    assert visitor.get(f"{CARDS}/{old}").status_code == 200
    response = student.delete(SHARE)
    assert (response.status_code, response.content) == (204, b"")
    assert visitor.get(f"{CARDS}/{old}").json() == NOT_FOUND
    assert student.get(SHARE).json()["enabled"] is False
    assert _share(student) != old
    assert visitor.get(f"{CARDS}/{old}").status_code == 404
    assert student.delete(SHARE).status_code == 204
    assert student.delete(SHARE).status_code == 204  # also with no card


def test_revoking_works_after_the_path_stopped_being_live(
    student: TestClient, db_session: Session
) -> None:
    _complete(student, "html")
    _share(student)
    db_session.execute(text("UPDATE paths SET status = 'draft' WHERE slug = 'web-development'"))
    assert student.delete(SHARE).status_code == 204
    assert db_session.scalar(select(func.count()).select_from(ProgressCard)) == 0


def test_the_public_card_has_exactly_the_agreed_fields(
    student: TestClient, visitor: TestClient
) -> None:
    _complete(student, "html")
    token = _share(student)
    response = visitor.get(f"{CARDS}/{token}")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert set(body) == {"first_name", "path", "field", "reached_depth", "percent"}
    assert body["first_name"] == "Layla"
    assert body["path"]["slug"] == WEB and set(body["path"]["title"]) == {"ar", "en"}
    assert set(body["field"]) == {"slug", "name"}
    assert (body["reached_depth"], body["percent"]) == (None, 17)
    assert "tadrij.example" not in response.text and "example.test" not in response.text


@pytest.mark.parametrize(
    ("display_name", "shown"),
    [
        ("Sara", "Sara"),
        ("  Omar   Al Khatib ", "Omar"),
        ("ليلى حداد", "ليلى"),
        ("X" * 80, "X" * 40),
        ("jane@example.com Smith", "Smith"),
        ("+962791234567 Ali", "Ali"),
        ("https://x.example Ali", "Ali"),
        ("www.x.example Ali", "Ali"),
        ("x.com Ali", "Ali"),
        ("0791234567 Ali", "Ali"),
        ("jane@example.com", "Learner"),
        ("name @ x.com", "Learner"),
        ("Sara @jane", "Learner"),
        ("عبد الرحمن حداد", "عبد الرحمن"),
        ("Abd al-Rahman Haddad", "Abd al-Rahman"),
        ("Abu Bakr Ali", "Abu Bakr"),
        ("أبو بكر", "أبو بكر"),
        ("Abdul", "Abdul"),
        ("Abdel " + "X" * 60, ("Abdel " + "X" * 60)[:40]),
    ],
)
def test_only_the_first_word_of_the_name_is_shown(
    sign_up: Student, visitor: TestClient, display_name: str, shown: str
) -> None:
    learner = sign_up(display_name)
    _complete(learner, "html")
    token = _share(learner)
    assert visitor.get(f"{CARDS}/{token}").json()["first_name"] == shown


def test_the_public_schema_forbids_extra_fields_and_has_no_private_data(
    visitor: TestClient,
) -> None:
    schemas = visitor.get("/openapi.json").json()["components"]["schemas"]
    card = schemas["PublicCard"]
    assert card["additionalProperties"] is False
    assert set(card["properties"]) == {"first_name", "path", "field", "reached_depth", "percent"}
    assert schemas["CardPath"]["additionalProperties"] is False
    assert schemas["ShareState"]["additionalProperties"] is False
    for name in ("PublicCard", "CardPath", "ShareState"):
        keys = " ".join(schemas[name]["properties"])
        assert not any(word in keys for word in ("email", "id", "last", "date", "created"))


@pytest.mark.parametrize("token", ["a" * 21, "a" * 23, "a" * 22, "!" * 22, "a" * 200])
def test_malformed_and_unknown_tokens_are_the_same_404(visitor: TestClient, token: str) -> None:
    response = visitor.get(f"{CARDS}/{token}")
    assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_the_card_is_computed_live(student: TestClient, visitor: TestClient) -> None:
    for topic in ("html", "javascript"):
        _complete(student, topic)
    token = _share(student)
    before = visitor.get(f"{CARDS}/{token}").json()["percent"]
    assert student.delete(f"{BASE}/topics/javascript/levels/essentials").status_code == 200
    assert visitor.get(f"{CARDS}/{token}").json()["percent"] < before
    _finish_essentials(student)
    body = visitor.get(f"{CARDS}/{token}").json()
    assert (body["reached_depth"], body["percent"]) == ("essentials", 100)
    assert student.delete(f"{BASE}/topics/deployment/levels/essentials").status_code == 200
    assert visitor.get(f"{CARDS}/{token}").json()["reached_depth"] is None


def test_a_draft_path_hides_the_card_but_keeps_the_row(
    student: TestClient, visitor: TestClient, db_session: Session
) -> None:
    _complete(student, "html")
    token = _share(student)
    path = db_session.scalars(select(Path).where(Path.slug == WEB)).one()
    path.status = "draft"
    db_session.flush()
    assert visitor.get(f"{CARDS}/{token}").json() == NOT_FOUND
    assert db_session.scalar(select(func.count()).select_from(ProgressCard)) == 1
    path.status = "live"
    db_session.flush()
    assert visitor.get(f"{CARDS}/{token}").status_code == 200


def test_deleting_the_account_deletes_its_cards(
    student: TestClient, visitor: TestClient, db_session: Session
) -> None:
    _complete(student, "html")
    token = _share(student)
    account = db_session.scalars(select(Account).order_by(Account.id.desc())).first()
    assert account is not None
    db_session.execute(delete(Account).where(Account.id == account.id))
    assert db_session.scalar(select(func.count()).select_from(ProgressCard)) == 0
    assert visitor.get(f"{CARDS}/{token}").status_code == 404


def test_one_learner_cannot_read_or_delete_anothers_card(
    sign_up: Student, visitor: TestClient
) -> None:
    owner, other = sign_up("Nour Saleh"), sign_up("Omar Khalil")
    _complete(owner, "html")
    token = _share(owner)
    assert other.get(SHARE).json()["enabled"] is False
    assert other.delete(SHARE).status_code == 204
    assert visitor.get(f"{CARDS}/{token}").status_code == 200
    assert owner.get(SHARE).json()["enabled"] is True


def test_the_table_enforces_the_token_pattern_and_one_card_per_learner_and_path(
    db_session: Session,
) -> None:
    account = db_session.scalars(select(Account)).first()
    path = db_session.scalars(select(Path).where(Path.slug == WEB)).one()
    assert account is not None
    now = db_session.scalar(select(func.now()))
    for token in ("short", "a" * 21 + "!", "a" * 23):
        with pytest.raises((IntegrityError, DataError)), db_session.begin_nested():
            db_session.add(
                ProgressCard(account_id=account.id, path_id=path.id, token=token, created_at=now)
            )
            db_session.flush()
    db_session.add(
        ProgressCard(account_id=account.id, path_id=path.id, token="a" * 22, created_at=now)
    )
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(
            ProgressCard(account_id=account.id, path_id=path.id, token="b" * 22, created_at=now)
        )
        db_session.flush()


def _png(content: bytes) -> Image.Image:
    image = Image.open(BytesIO(content))
    image.load()
    return image


def test_the_preview_image_is_a_png_that_is_never_cached(
    student: TestClient, visitor: TestClient
) -> None:
    _complete(student, "html")
    token = _share(student)
    for lang in ("ar", "en"):
        response = visitor.get(f"/api/seo/og/progress/{token}.png?lang={lang}")
        assert response.status_code == 200 and response.headers["content-type"] == "image/png"
        assert response.headers["cache-control"] == "no-store"
        assert _png(response.content).size == (1200, 630)
    student.delete(SHARE)
    gone = visitor.get(f"/api/seo/og/progress/{token}.png?lang=en")
    assert (gone.status_code, gone.json()["code"]) == (404, "not_found")
    assert visitor.get("/api/seo/og/progress/unknown.png").status_code == 404


def test_the_card_page_says_who_and_where_but_is_never_indexed(
    student: TestClient, visitor: TestClient
) -> None:
    _complete(student, "html")
    token = _share(student)
    english = visitor.get(f"/api/seo/page/en/p/{token}")
    assert english.status_code == 200
    assert english.headers["cache-control"] == "no-store"
    assert english.headers["x-robots-tag"] == "noindex, nofollow"
    assert "etag" not in english.headers
    page = read_page(english.text)
    assert page.metas["robots"] == "noindex, nofollow"
    assert page.title.startswith("Layla is 17% through ")
    assert page.metas["og:image"] == f"{ORIGIN}/api/seo/og/progress/{token}.png?lang=en"
    assert page.metas["og:title"] == page.title and page.metas["og:description"]
    assert "application/ld+json" not in english.text
    arabic = visitor.get(f"/api/seo/page/p/{token}")
    assert arabic.status_code == 200 and "Layla" in arabic.text
    assert read_page(arabic.text).html_attrs["lang"] == "ar"


def test_a_revoked_card_page_is_a_404_at_once_even_within_the_page_cache_time(
    student: TestClient, visitor: TestClient
) -> None:
    _complete(student, "html")
    token = _share(student)
    assert visitor.get(f"/api/seo/page/p/{token}").status_code == 200
    student.delete(SHARE)
    gone = visitor.get(f"/api/seo/page/p/{token}")
    assert gone.status_code == 404 and gone.headers["cache-control"] == "no-store"
    assert "Layla" not in gone.text
    assert gone.headers["x-robots-tag"] == "noindex"
    malformed = visitor.get("/api/seo/page/p/not-a-token")
    assert malformed.status_code == 404 and malformed.headers["cache-control"] == "no-store"


def test_cards_are_not_in_the_sitemap_and_robots_keeps_crawlers_out(
    student: TestClient, visitor: TestClient
) -> None:
    _complete(student, "html")
    token = _share(student)
    assert token not in visitor.get("/api/seo/sitemap.xml").text
    assert "/p/" not in visitor.get("/api/seo/sitemap.xml").text
    robots = visitor.get("/api/seo/robots.txt").text
    assert "Disallow: /p/" in robots and "Disallow: /en/p/" in robots


def test_the_share_write_is_limited_per_account(app_factory: AppFactory) -> None:
    limited = with_csrf(client_for(app_factory(rate_limit_account_writes_per_minute=2)))
    body = {
        "display_name": "Rate Tester",
        "email": f"card-{next(_emails)}@example.test",
        "password": "correct horse battery",
    }
    assert limited.post("/api/auth/sign-up", json=body).status_code == 201
    codes = [limited.put(SHARE).status_code for _ in range(4)]
    assert codes[:2] == [409, 409] and set(codes[2:]) == {429}


def test_the_card_reads_run_a_fixed_number_of_statements(
    sign_up: Student, visitor: TestClient, engine: Engine
) -> None:
    few, many = sign_up(), sign_up()
    _complete(few, "html")
    _finish_essentials(many)
    tokens = (_share(few), _share(many))
    counts: dict[str, list[int]] = {"state": [], "card": [], "image": [], "page": []}
    for learner, token in zip((few, many), tokens, strict=True):
        for name, call in (
            ("state", lambda learner=learner: learner.get(SHARE)),
            ("card", lambda token=token: visitor.get(f"{CARDS}/{token}")),
            ("image", lambda token=token: visitor.get(f"/api/seo/og/progress/{token}.png")),
            ("page", lambda token=token: visitor.get(f"/api/seo/page/p/{token}")),
        ):
            with _count_statements(engine) as seen:
                assert call().status_code == 200
            counts[name].append(len(seen))
    for name, pair in counts.items():
        assert pair[0] == pair[1], name
    assert counts["card"][0] <= 8 and counts["state"][0] <= 10
