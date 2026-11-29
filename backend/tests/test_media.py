"""Media URLs and user-typed URLs, through probe routes (no item-1 endpoint takes a URL)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import AppFactory, client_for, with_csrf
from tests.probes import probe_router

HTTPS_PREFIX = "https://example.org/"


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return with_csrf(client_for(app_factory(extra_routers=[probe_router])))


def _post_link(probe: TestClient, **body: Any) -> Any:
    return probe.post("/api/probe/links", json=body)


def test_a_media_key_becomes_a_url_on_the_media_base(probe: TestClient) -> None:
    response = probe.get("/api/probe/media", params={"stored": "id/1011/640/360"})
    assert response.json() == {"url": "https://picsum.photos/id/1011/640/360"}


@pytest.mark.parametrize(
    "stored",
    [
        "https://picsum.photos/id/1/10/10",
        "https://www.youtube-nocookie.com/embed/abc",
        "https://player.vimeo.com/video/1",
    ],
)
def test_an_https_url_on_a_media_host_is_returned_unchanged(probe: TestClient, stored: str) -> None:
    assert probe.get("/api/probe/media", params={"stored": stored}).json() == {"url": stored}


@pytest.mark.parametrize(
    "stored",
    [
        "covers/../secrets",
        "covers//intro.webp",
        "/covers/intro.webp",
        "http://picsum.photos/id/1/10/10",
        "https://cdn.evil.example/x.webp",
        "",
    ],
)
def test_any_other_stored_value_is_refused_without_echoing_it(
    probe: TestClient, stored: str, capsys: pytest.CaptureFixture[str]
) -> None:
    response = probe.get("/api/probe/media", params={"stored": stored})
    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    logged = capsys.readouterr().out
    assert "InvalidMediaError" in logged
    assert not stored or stored not in logged


def test_an_https_url_of_2048_characters_is_accepted(probe: TestClient) -> None:
    link = HTTPS_PREFIX + "a" * (2048 - len(HTTPS_PREFIX))
    response = _post_link(probe, link=link)
    assert response.status_code == 200
    assert response.json()["link"] == link


def test_a_url_is_trimmed_and_its_scheme_and_host_lowercased(probe: TestClient) -> None:
    response = _post_link(probe, link="  HTTPS://Example.ORG/Path?q=A#Frag ")
    assert response.json()["link"] == "https://example.org/Path?q=A#Frag"


@pytest.mark.parametrize(
    "link",
    [
        HTTPS_PREFIX + "a" * (2049 - len(HTTPS_PREFIX)),
        "http://example.org/",
        "javascript:alert(1)",
        "https:///no-host",
        "https://user:pass@example.org/",
        "https://user@example.org/",
        "https://192.168.1.10/",
        "https://[::1]/",
        "https://[2001:db8::1]/",
        "https://2130706433/",
        "https://localhost/",
        "https://example.org:99999/",
        "https://example.org:0/",
        "https://example.org/path\u202etxt.exe",
        "https://example.org/a?q=\u200eb",
        "https://example.org/a\u200bb",
        "https://exa mple.org/",
        "ftp://example.org/",
        "",
    ],
)
def test_a_unsafe_or_malformed_url_is_invalid_url(probe: TestClient, link: str) -> None:
    response = _post_link(probe, link=link)
    assert response.status_code == 422
    assert response.json()["fields"] == {"link": "invalid_url"}


@pytest.mark.parametrize(
    ("video", "status"),
    [
        ("https://www.youtube-nocookie.com/embed/x", 200),
        ("https://WWW.YOUTUBE-NOCOOKIE.COM/embed/x", 200),
        ("https://youtube-nocookie.com/embed/x", 422),
        ("https://www.youtube-nocookie.com.evil.example/embed/x", 422),
        ("http://www.youtube-nocookie.com/embed/x", 422),
    ],
)
def test_allowed_host_url_accepts_only_its_hosts(
    probe: TestClient, video: str, status: int
) -> None:
    response = _post_link(probe, link="https://example.org/", video=video)
    assert response.status_code == status
    if status == 422:
        assert response.json()["fields"] == {"video": "invalid_url"}


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://www.youtube-nocookie.com/embed/x", True),
        ("https://player.vimeo.com/video/1", True),
        ("http://www.youtube-nocookie.com/embed/x", False),
        ("https://www.youtube.com/embed/x", False),
        ("https://picsum.photos/id/1/10/10", False),
    ],
)
def test_embeds_are_allowed_only_over_https_on_the_allowed_hosts(
    probe: TestClient, url: str, allowed: bool
) -> None:
    assert probe.get("/api/probe/embed", params={"url": url}).json() == {"allowed": allowed}


def test_url_fields_are_documented_as_bounded_uris(probe: TestClient) -> None:
    schema = probe.get("/openapi.json").json()["components"]["schemas"]["LinkBody"]
    link = schema["properties"]["link"]
    assert (link["type"], link["format"], link["maxLength"]) == ("string", "uri", 2048)
