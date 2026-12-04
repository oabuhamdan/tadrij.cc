"""Owner live sessions, feature `recording`: add, replace and remove a recording (O05)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session

from app.core import clock
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.live.models import LiveSession
from tests.conftest import AppFactory, client_for, with_csrf

BASE = "/api/owner/paths/web-development/live/sessions"
ENDED = "html-css-intro"  # web-development, ended before the frozen clock
UPCOMING = "first-github-repo"
RECORDING = f"{BASE}/{ENDED}/recording"
PUBLIC = f"/api/live/sessions/{ENDED}"
YOUTUBE = "https://www.youtube.com/watch?v=abc123XYZ"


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


def _put(client: TestClient, url: str, slug: str = ENDED) -> object:
    return client.put(f"{BASE}/{slug}/recording", json={"recording_url": url})


def _invalid(response: object) -> None:
    assert response.status_code == 422, response.text  # type: ignore[attr-defined]
    fields = response.json()["fields"]  # type: ignore[attr-defined]
    assert fields == {"recording_url": "invalid_url"}, fields


def test_access_rules(sign_in: Callable[[str | None], TestClient], app_factory: AppFactory) -> None:
    for method in ("put", "delete"):
        for who, status in ((None, 401), ("nour", 403), ("sara", 403)):
            response = sign_in(who).request(method, RECORDING, json={"recording_url": YOUTUBE})
            assert response.status_code == status, (method, who)
    assert _put(sign_in("muna"), YOUTUBE).status_code == 200  # type: ignore[attr-defined]
    assert sign_in("layla").delete(RECORDING).status_code == 200
    other = sign_in("sara").put(
        "/api/owner/paths/data-analysis/live/sessions/html-css-intro/recording",
        json={"recording_url": YOUTUBE},
    )
    assert other.status_code == 404
    assert other.json()["code"] == "session_not_found"
    client = client_for(app_factory())
    client.post(
        "/api/auth/sign-in",
        json={"email": "layla@tadrij.example", "password": get_settings().demo_account_password},
    )
    assert client.put(RECORDING, json={"recording_url": YOUTUBE}).status_code == 403


@pytest.mark.parametrize(
    ("given", "stored"),
    [
        (YOUTUBE, YOUTUBE),
        ("https://youtu.be/abc123XYZ", "https://youtu.be/abc123XYZ"),
        (
            "https://www.youtube-nocookie.com/embed/abc123XYZ",
            "https://www.youtube-nocookie.com/embed/abc123XYZ",
        ),
        ("HTTPS://Vimeo.com/123456789", "https://vimeo.com/123456789"),
        (
            "  https://player.vimeo.com/video/123456789  ",
            "https://player.vimeo.com/video/123456789",
        ),
    ],
)
def test_a_supported_link_is_normalized_and_published(
    sign_in: Callable[[str | None], TestClient], given: str, stored: str
) -> None:
    layla = sign_in("layla")
    response = _put(layla, given)
    assert response.status_code == 200, response.text  # type: ignore[attr-defined]
    assert response.json()["recording_url"] == stored  # type: ignore[attr-defined]
    detail = sign_in(None).get(PUBLIC).json()
    assert detail["recording_url"] == stored
    assert detail["recording_embed_url"] is not None
    past = sign_in(None).get("/api/live/sessions?when=past&limit=50").json()["items"]
    assert ENDED in [card["slug"] for card in past]


@pytest.mark.parametrize(
    "url",
    [
        "http://www.youtube.com/watch?v=abc123XYZ",
        "https://example.com/watch?v=abc123XYZ",
        "https://www.youtube.com.evil.example/watch?v=abc123XYZ",
        "https://evilyoutu.be/abc123XYZ",
        "https://notvimeo.com/123456789",
        "https://127.0.0.1/watch?v=abc123XYZ",
        "https://user:pw@www.youtube.com/watch?v=abc123XYZ",
        "https://www.youtube.com/feed/subscriptions",
        "https://vimeo.com/channels/staffpicks",
        "javascript:alert(1)",
        "",
    ],
)
def test_an_unsafe_or_unsupported_link_is_refused(
    sign_in: Callable[[str | None], TestClient], url: str
) -> None:
    _invalid(_put(sign_in("layla"), url))


def test_link_length_boundaries(sign_in: Callable[[str | None], TestClient]) -> None:
    layla = sign_in("layla")
    prefix = "https://www.youtube.com/watch?v="
    ok = prefix + "a" * (2048 - len(prefix))
    _invalid(_put(layla, prefix + "a" * (2049 - len(prefix))))
    _invalid(_put(layla, ok))  # 2048 characters but not a valid video id
    long_ok = "https://vimeo.com/123456789?" + "a" * (2048 - len("https://vimeo.com/123456789?"))
    assert len(long_ok) == 2048
    assert _put(layla, long_ok).status_code == 200  # type: ignore[attr-defined]


def test_extra_fields_are_refused(sign_in: Callable[[str | None], TestClient]) -> None:
    response = sign_in("layla").put(RECORDING, json={"recording_url": YOUTUBE, "x": 1})
    assert response.status_code == 422


def test_a_recording_waits_for_the_end_of_the_session(
    sign_in: Callable[[str | None], TestClient], db_session: Session
) -> None:
    layla = sign_in("layla")
    refused = _put(layla, YOUTUBE, UPCOMING)
    assert refused.status_code == 409  # type: ignore[attr-defined]
    assert refused.json()["code"] == "session_not_ended"  # type: ignore[attr-defined]
    live = db_session.query(LiveSession).filter_by(slug=UPCOMING).one()
    path = f"{BASE}/{UPCOMING}/recording"
    live.starts_at = clock.now() - timedelta(minutes=live.duration_minutes) + timedelta(minutes=1)
    db_session.flush()
    assert layla.put(path, json={"recording_url": YOUTUBE}).status_code == 409
    live.starts_at = clock.now() - timedelta(minutes=live.duration_minutes)
    db_session.flush()
    assert layla.put(path, json={"recording_url": YOUTUBE}).status_code == 200


def test_putting_the_same_link_twice_changes_nothing(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    first = _put(layla, YOUTUBE).json()  # type: ignore[attr-defined]
    assert _put(layla, YOUTUBE).json() == first  # type: ignore[attr-defined]
    replaced = _put(layla, "https://vimeo.com/123456789").json()  # type: ignore[attr-defined]
    assert replaced["recording_url"] == "https://vimeo.com/123456789"


def test_removing_a_recording_is_idempotent_and_leaves_the_past_list(
    sign_in: Callable[[str | None], TestClient],
) -> None:
    layla = sign_in("layla")
    for _ in range(2):
        response = layla.delete(RECORDING)
        assert response.status_code == 200
        assert response.json()["recording_url"] is None
        assert response.json()["has_recording"] is False
    past = sign_in(None).get("/api/live/sessions?when=past&limit=50").json()["items"]
    assert ENDED not in [card["slug"] for card in past]
    assert layla.delete(f"{BASE}/{UPCOMING}/recording").status_code == 200
