"""GET /api/site and GET /api/viewer (spec feature 3 `site-shell`), and `CONTACT_EMAIL`."""

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.app_factory import create_app
from app.core.settings import DEV_CONTACT_EMAIL, UnsafeConfigurationError
from tests.conftest import AppFactory, client_for, make_settings, with_csrf
from tests.test_settings import production

SHELL_PATHS = ["/api/site", "/api/viewer"]


def _email_of_length(length: int) -> str:
    domain = "@masar.org"
    return "a" * (length - len(domain)) + domain


def test_site_returns_the_configured_contact_email_with_a_public_cache(
    app_factory: AppFactory,
) -> None:
    client = client_for(app_factory(contact_email="hello@masar.org"))
    response = client.get("/api/site")
    assert response.status_code == 200
    assert response.json() == {"contact_email": "hello@masar.org"}
    assert response.headers["cache-control"] == "public, max-age=300"


def test_viewer_is_null_for_a_visitor_and_never_cached(client: TestClient) -> None:
    response = client.get("/api/viewer")
    assert response.status_code == 200
    assert response.json() == {"viewer": None}
    assert response.headers["cache-control"] == "no-store"


def test_the_viewer_schema_exposes_only_the_display_name_and_panels(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    viewer = schemas["Viewer"]
    assert set(viewer["properties"]) == {"display_name", "panels"}
    assert viewer["additionalProperties"] is False
    assert viewer["properties"]["display_name"]["maxLength"] == 80
    assert viewer["properties"]["display_name"]["minLength"] == 1
    assert schemas["Panel"]["enum"] == ["student", "owner", "admin"]


@pytest.mark.parametrize("path", SHELL_PATHS)
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_an_unsafe_method_without_a_csrf_token_is_refused_first(
    client: TestClient, path: str, method: str
) -> None:
    response = client.request(method, path)
    assert response.status_code == 403
    assert response.json() == {
        "code": "csrf_failed",
        "message": response.json()["message"],
        "fields": {},
    }


@pytest.mark.parametrize("path", SHELL_PATHS)
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_an_unsafe_method_with_a_csrf_token_is_a_405_envelope(
    client: TestClient, path: str, method: str
) -> None:
    response = with_csrf(client).request(method, path)
    assert response.status_code == 405
    assert response.json() == {
        "code": "method_not_allowed",
        "message": "Method not allowed.",
        "fields": {},
    }


@pytest.mark.parametrize("path", SHELL_PATHS)
def test_the_access_line_carries_the_request_id_and_no_contact_email(
    app_factory: AppFactory, capsys: pytest.CaptureFixture[str], path: str
) -> None:
    client = client_for(app_factory(contact_email="hello@masar.org"))
    capsys.readouterr()
    client.get(path, headers={"X-Request-ID": "trace-site-01"})
    output = capsys.readouterr().out
    records = [json.loads(line) for line in output.splitlines() if line.strip()]
    (access,) = [record for record in records if record["logger"] == "masar.access"]
    assert (access["route"], access["status"]) == (path, 200)
    assert access["request_id"] == "trace-site-01"
    assert "hello@masar.org" not in output


def test_a_contact_email_of_254_characters_is_accepted() -> None:
    email = _email_of_length(254)
    assert make_settings(contact_email=email).contact_email == email


@pytest.mark.parametrize(
    "refused",
    [
        _email_of_length(255),
        "a@",
        "hello.masar.org",
        "@masar.org",
        "a@b@masar.org",
        "hello@masar",
        "hello@masar.",
        "hello@.org",
        "hel lo@masar.org",
    ],
)
def test_a_malformed_contact_email_refuses_to_start(refused: str) -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(contact_email=refused)
    assert "contact_email" in str(error.value)
    assert refused not in str(error.value)


@pytest.mark.parametrize(
    "placeholder",
    [DEV_CONTACT_EMAIL, "hello@example.com", "hello@mail.example.com", "team@masar.example"],
)
def test_production_refuses_a_placeholder_contact_email(placeholder: str) -> None:
    overrides: dict[str, Any] = production(contact_email=placeholder)
    with pytest.raises(UnsafeConfigurationError) as refused:
        create_app(make_settings(**overrides))
    assert "CONTACT_EMAIL" in str(refused.value)
    assert placeholder not in str(refused.value)
