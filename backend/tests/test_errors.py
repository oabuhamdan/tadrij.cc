"""Every failure reaches the client as the envelope {code, message, fields}."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import AppFactory, client_for, with_csrf
from tests.probes import probe_router


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return with_csrf(client_for(app_factory(extra_routers=[probe_router])))


def test_unknown_api_path_is_a_404_envelope(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"code": "not_found", "message": "Not found.", "fields": {}}


def test_wrong_method_is_a_405_envelope(client: TestClient) -> None:
    response = with_csrf(client).delete("/api/health")
    assert response.status_code == 405
    assert response.json()["code"] == "method_not_allowed"
    assert response.json()["fields"] == {}


def test_an_unhandled_error_is_a_generic_500(probe: TestClient) -> None:
    response = probe.get("/api/probe/boom")
    assert response.status_code == 500
    assert response.json() == {
        "code": "internal_error",
        "message": "Something went wrong.",
        "fields": {},
    }
    assert "secret" not in response.text
    assert "Traceback" not in response.text


VALID: dict[str, Any] = {"profile": {"name": "Lina"}, "age": 30, "colour": "red"}


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        ({"age": 30, "colour": "red"}, {"profile": "missing"}),
        ({**VALID, "profile": {}}, {"profile.name": "missing"}),
        ({**VALID, "profile": {"name": "L"}}, {"profile.name": "too_short"}),
        ({**VALID, "profile": {"name": "L" * 11}}, {"profile.name": "too_long"}),
        ({**VALID, "age": 151}, {"age": "out_of_range"}),
        ({**VALID, "age": -1}, {"age": "out_of_range"}),
        ({**VALID, "age": "old"}, {"age": "invalid_format"}),
        ({**VALID, "colour": "blue"}, {"colour": "invalid_choice"}),
    ],
)
def test_body_validation_names_each_field_and_reason(
    probe: TestClient, body: dict[str, Any], fields: dict[str, str]
) -> None:
    response = probe.post("/api/probe/validate", json=body)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"] == fields


def test_a_valid_body_passes(probe: TestClient) -> None:
    assert probe.post("/api/probe/validate", json=VALID).json() == {"name": "Lina"}


def test_malformed_json_names_the_body_not_a_character_offset(probe: TestClient) -> None:
    response = probe.post(
        "/api/probe/validate", content=b"{bad", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["fields"] == {"body": "invalid_format"}


def test_query_validation_uses_the_parameter_name(probe: TestClient) -> None:
    assert probe.get("/api/probe/search").json()["fields"] == {"q": "missing"}
    too_long = probe.get("/api/probe/search", params={"q": "abcdef", "kind": "tree"})
    assert too_long.json()["fields"] == {"q": "too_long", "kind": "invalid_choice"}
    assert probe.get("/api/probe/search", params={"q": "abcde"}).status_code == 200
