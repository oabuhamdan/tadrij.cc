"""GET /api/missing-arabic (feature `missing-arabic`): the public list of English-only resources."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, select, update
from sqlalchemy.orm import Session

from app.roadmap_map.models import Resource
from app.roadmaps.models import Path

URL = "/api/missing-arabic"
SEEDED_ENGLISH_ONLY = {"JavaScript in two hours", "JavaScript from scratch (full course)"}


def _titles(client: TestClient, query: str = "") -> list[str]:
    return [item["resource"]["title"]["en"] for item in client.get(f"{URL}{query}").json()["items"]]


@contextmanager
def _count_statements(engine: Engine) -> Iterator[list[str]]:
    seen: list[str] = []

    def record(*args: Any) -> None:
        if "SAVEPOINT" not in args[2]:
            seen.append(args[2])

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_the_seeded_english_only_resources_are_listed_signed_out(client: TestClient) -> None:
    response = client.get(URL)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 3
    first = body["items"][0]
    assert first["path"] == {
        "slug": "web-development",
        "title": {"ar": "تطوير الويب", "en": "Web Development"},
    }
    assert first["topic"]["slug"] == "javascript"
    assert first["depth"] == "essentials"
    assert first["resource"]["kind"] == "video"
    assert first["resource"]["url"].startswith("https://")
    assert set(_titles(client)) >= SEEDED_ENGLISH_ONLY


def test_only_english_resources_are_listed(client: TestClient, db_session: Session) -> None:
    english = set(
        db_session.scalars(select(Resource.title_en).where(Resource.language == "en")).all()
    )
    assert set(_titles(client, "?limit=100")) == english
    db_session.execute(update(Resource).values(language="ar"))
    assert client.get(URL).json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_a_path_that_is_not_live_is_never_listed(client: TestClient, db_session: Session) -> None:
    before = client.get(URL).json()["total"]
    for status in ("draft", "coming_soon"):
        db_session.execute(update(Path).where(Path.slug == "web-development").values(status=status))
        db_session.flush()
        assert client.get(URL).json()["total"] < before
        assert "web-development" not in {
            item["path"]["slug"] for item in client.get(f"{URL}?limit=100").json()["items"]
        }


def test_the_list_is_paginated(client: TestClient) -> None:
    everything = _titles(client, "?limit=100")
    assert len(everything) >= 3
    assert _titles(client, "?limit=1") == everything[:1]
    assert _titles(client, "?limit=2&offset=1") == everything[1:3]
    assert client.get(f"{URL}?limit=1").json()["total"] == len(everything)
    assert _titles(client, "?offset=10000") == []


def test_the_list_can_be_limited_to_one_path(client: TestClient) -> None:
    body = client.get(f"{URL}?path=web-development&limit=100").json()
    assert body["total"] >= 3
    assert {item["path"]["slug"] for item in body["items"]} == {"web-development"}
    nothing = client.get(f"{URL}?path=no-such-path").json()
    assert (nothing["total"], nothing["items"]) == (0, [])


@pytest.mark.parametrize("query", ["path=Bad_Slug", "limit=0", "limit=101", "offset=-1", "limit=x"])
def test_a_bad_page_is_a_validation_error_in_the_envelope(client: TestClient, query: str) -> None:
    response = client.get(f"{URL}?{query}")
    assert response.status_code == 422
    assert set(response.json()) >= {"code", "message", "fields"}


def test_a_page_costs_a_fixed_number_of_statements(client: TestClient, engine: Engine) -> None:
    with _count_statements(engine) as small:
        client.get(f"{URL}?limit=1")
    with _count_statements(engine) as large:
        client.get(f"{URL}?limit=100")
    assert len(small) == len(large)
    assert len(small) <= 4


def test_the_response_shows_nothing_private(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    fields = {
        name
        for model in ("MissingArabicItem", "MissingPathRef", "MissingTopicRef", "MissingResource")
        for name in schemas[model]["properties"]
    }
    assert fields.isdisjoint({"id", "owner_id", "status", "email", "language"})
