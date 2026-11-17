"""PageParams and Page[T]: limit 1..100 (default 20), offset 0..10000 (default 0)."""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import AppFactory, client_for
from tests.probes import probe_router


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return client_for(app_factory(extra_routers=[probe_router]))


def test_defaults_give_the_first_twenty(probe: TestClient) -> None:
    body = probe.get("/api/probe/numbers").json()
    assert body == {"items": list(range(20)), "total": 250, "limit": 20, "offset": 0}


@pytest.mark.parametrize(("limit", "offset"), [(1, 0), (100, 0), (20, 10_000)])
def test_boundaries_are_accepted(probe: TestClient, limit: int, offset: int) -> None:
    body = probe.get("/api/probe/numbers", params={"limit": limit, "offset": offset}).json()
    assert (body["limit"], body["offset"]) == (limit, offset)
    assert body["items"] == list(range(250))[offset : offset + limit]


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"limit": 0}, "limit"),
        ({"limit": 101}, "limit"),
        ({"offset": -1}, "offset"),
        ({"offset": 10_001}, "offset"),
    ],
)
def test_out_of_range_is_rejected(probe: TestClient, params: dict[str, int], field: str) -> None:
    response = probe.get("/api/probe/numbers", params=params)
    assert response.status_code == 422
    assert response.json()["fields"] == {field: "out_of_range"}
