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
    domain = "@tadrij.org"
    return "a" * (length - len(domain)) + domain


def test_site_returns_the_configured_contact_email_with_a_public_cache(
    app_factory: AppFactory,
) -> None:
    client = client_for(app_factory(contact_email="hello@tadrij.org"))
    response = client.get("/api/site")
    assert response.status_code == 200
    body = response.json()
    assert body["contact_email"] == "hello@tadrij.org"
    assert response.headers["cache-control"] == "public, max-age=300"
    assert body["brand"]["name"] == {"ar": "تدريج", "en": "Tadrij"}
    assert body["brand"]["mark"] == "م"
    assert set(body["brand"]["tagline"]) == {"ar", "en"}
    assert body["public_base_url"] == "http://localhost:5273"
    assert body["legal_reviewed"] is False


def test_site_reports_the_configured_brand_origin_and_legal_state(
    app_factory: AppFactory,
) -> None:
    client = client_for(
        app_factory(
            brand_name_en="Tariq",
            brand_mark="T",
            public_base_url="https://tariq.test",
            legal_reviewed=True,
        )
    )
    body = client.get("/api/site").json()
    assert body["brand"]["name"]["en"] == "Tariq" and body["brand"]["mark"] == "T"
    assert body["public_base_url"] == "https://tariq.test"
    assert body["legal_reviewed"] is True


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("google_site_verification", 'abc"><script>'),
        ("bing_site_verification", "has space"),
        ("google_site_verification", "a" * 101),
        ("brand_name_en", "x" * 41),
        ("brand_name_ar", ""),
        ("brand_name_en", " padded "),
        ("brand_tagline_en", "x" * 161),
        ("brand_mark", "abc"),
        ("ga_measurement_id", "UA-12345-1"),
        ("ga_measurement_id", "g-abcdef12"),
        ("ga_measurement_id", "G-ABC"),
        ("ga_measurement_id", 'G-ABCDEF12"><script>'),
        ("ga_measurement_id", "G-ABCDEF12\n"),
        ("web_shell_url", "ftp://web/index.html"),
        ("web_shell_url", "http:///index.html"),
    ],
)
def test_a_bad_brand_or_verification_setting_refuses_to_start(key: str, bad: str) -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(**{key: bad})
    assert key in str(error.value)
    assert not bad or bad not in str(error.value)


def test_a_good_token_and_both_shell_forms_are_accepted() -> None:
    settings = make_settings(
        google_site_verification="aB3-_x",
        bing_site_verification="",
        web_shell_url="http://web:8080/index.html",
    )
    assert settings.google_site_verification == "aB3-_x"
    assert make_settings(web_shell_url="/srv/index.html").web_shell_url == "/srv/index.html"


def test_site_exposes_the_analytics_id_only_when_set(app_factory: AppFactory) -> None:
    assert client_for(app_factory()).get("/api/site").json()["ga_measurement_id"] == ""
    on = client_for(app_factory(ga_measurement_id="G-ABCDEF1234"))
    assert on.get("/api/site").json()["ga_measurement_id"] == "G-ABCDEF1234"
    assert make_settings(ga_measurement_id="G-ABCDEF12").ga_measurement_id == "G-ABCDEF12"


def test_viewer_is_null_for_a_visitor_and_never_cached(client: TestClient) -> None:
    response = client.get("/api/viewer")
    assert response.status_code == 200
    assert response.json() == {"viewer": None}
    assert response.headers["cache-control"] == "no-store"


def test_the_viewer_schema_exposes_only_the_display_name_panels_and_verified_flag(
    client: TestClient,
) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    viewer = schemas["Viewer"]
    assert set(viewer["properties"]) == {"display_name", "panels", "email_verified"}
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
    client = client_for(app_factory(contact_email="hello@tadrij.org"))
    capsys.readouterr()
    client.get(path, headers={"X-Request-ID": "trace-site-01"})
    output = capsys.readouterr().out
    records = [json.loads(line) for line in output.splitlines() if line.strip()]
    (access,) = [record for record in records if record["logger"] == "tadrij.access"]
    assert (access["route"], access["status"]) == (path, 200)
    assert access["request_id"] == "trace-site-01"
    assert "hello@tadrij.org" not in output


def test_a_contact_email_of_254_characters_is_accepted() -> None:
    email = _email_of_length(254)
    assert make_settings(contact_email=email).contact_email == email


@pytest.mark.parametrize(
    "refused",
    [
        _email_of_length(255),
        "a@",
        "hello.tadrij.org",
        "@tadrij.org",
        "a@b@tadrij.org",
        "hello@tadrij",
        "hello@tadrij.",
        "hello@.org",
        "hel lo@tadrij.org",
    ],
)
def test_a_malformed_contact_email_refuses_to_start(refused: str) -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(contact_email=refused)
    assert "contact_email" in str(error.value)
    assert refused not in str(error.value)


@pytest.mark.parametrize(
    "placeholder",
    [DEV_CONTACT_EMAIL, "hello@example.com", "hello@mail.example.com", "team@tadrij.example"],
)
def test_production_refuses_a_placeholder_contact_email(placeholder: str) -> None:
    overrides: dict[str, Any] = production(contact_email=placeholder)
    with pytest.raises(UnsafeConfigurationError) as refused:
        create_app(make_settings(**overrides))
    assert "CONTACT_EMAIL" in str(refused.value)
    assert placeholder not in str(refused.value)
