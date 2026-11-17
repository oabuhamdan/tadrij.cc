"""Each test runs in its own rolled-back transaction (these two run in file order)."""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import AppFactory, client_for
from tests.probes import probe_router


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return client_for(app_factory(extra_routers=[probe_router]))


def test_a_row_written_through_the_api_is_visible_in_the_same_test(probe: TestClient) -> None:
    assert probe.get("/api/probe/counters/write").json() == {"count": 1}
    assert probe.get("/api/probe/counters/count").json() == {"count": 1}


def test_the_row_from_the_previous_test_is_gone(probe: TestClient) -> None:
    assert probe.get("/api/probe/counters/count").json() == {"count": 0}
