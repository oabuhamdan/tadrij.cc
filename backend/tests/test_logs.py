"""Request ids and structured logs: JSON lines on stdout, no personal data, also under uvicorn."""

import json
import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from tests.conftest import AppFactory, client_for, with_csrf
from tests.probes import probe_router

BACKEND_DIR = Path(__file__).resolve().parents[1]
EMAIL = "lina.haddad@example.org"
CLIENT_ADDRESS = "203.0.113.7"
UUID_LENGTH = 36


@pytest.fixture
def probe(app_factory: AppFactory) -> TestClient:
    return client_for(app_factory(extra_routers=[probe_router]), client=(CLIENT_ADDRESS, 50000))


def _records(output: str) -> list[dict[str, Any]]:
    """Every stdout line must be one JSON object."""
    return [json.loads(line) for line in output.splitlines() if line.strip()]


def _access_lines(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [record for record in records if record["logger"] == "tadrij.access"]


@pytest.mark.parametrize(
    "incoming", ["a" * 8, "A1-b2-C3" * 8, "0f8fad5b-d9cb-469f-a165-70867728950e"]
)
def test_a_well_formed_request_id_is_echoed(probe: TestClient, incoming: str) -> None:
    response = probe.get("/api/health", headers={"X-Request-ID": incoming})
    assert response.headers["x-request-id"] == incoming


@pytest.mark.parametrize("incoming", ["a" * 7, "a" * 65, "abc_defgh", "abcdefgh\n", "abc defgh"])
def test_a_malformed_request_id_is_replaced_by_a_uuid(probe: TestClient, incoming: str) -> None:
    response = probe.get("/api/health", headers={"X-Request-ID": incoming})
    echoed = response.headers["x-request-id"]
    assert echoed != incoming
    assert len(echoed) == UUID_LENGTH


def test_every_record_of_a_request_carries_its_id(
    probe: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    probe.get("/api/probe/log", headers={"X-Request-ID": "trace-0001"})
    records = _records(capsys.readouterr().out)
    mine = [record for record in records if record["logger"] in {"tadrij.probe", "tadrij.access"}]
    assert [record["logger"] for record in mine] == ["tadrij.probe", "tadrij.access"]
    assert {record["request_id"] for record in mine} == {"trace-0001"}


def test_the_access_line_names_the_route_template_and_nothing_personal(
    probe: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    probe.cookies.set("tadrij_session", "cookie-value-123")
    with_csrf(probe)  # the token is bound to the session cookie, so set the cookie first
    capsys.readouterr()
    probe.post(
        "/api/probe/validate?email=" + EMAIL,
        json={"profile": {"name": "Lina"}, "age": 30, "colour": "red", "note": "body-text-xyz"},
        headers={"X-Request-ID": "trace-0002", "User-Agent": "agent-string-abc"},
    )
    output = capsys.readouterr().out
    (line,) = _access_lines(_records(output))
    assert line["route"] == "/api/probe/validate"
    assert (line["method"], line["status"], line["level"]) == ("POST", 200, "INFO")
    assert line["msg"] == "request finished"
    assert isinstance(line["duration_ms"], float)
    assert line["ts"] == "2026-10-20T14:00:00+00:00"
    for secret in (EMAIL, "email=", CLIENT_ADDRESS, "cookie-value-123", "body-text-xyz"):
        assert secret not in output
    assert "agent-string-abc" not in output
    assert probe.headers["X-CSRF-Token"] not in output


def test_a_path_parameter_is_logged_as_its_template(
    probe: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    probe.get("/api/does-not-exist/" + EMAIL)
    (line,) = _access_lines(_records(capsys.readouterr().out))
    assert line["route"] is None
    assert line["status"] == 404


def test_an_unhandled_error_logs_its_stack_with_the_request_id(
    probe: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    probe.get("/api/probe/boom", headers={"X-Request-ID": "trace-0003"})
    records = _records(capsys.readouterr().out)
    (error,) = [record for record in records if record["logger"] == "tadrij.errors"]
    assert error["level"] == "ERROR"
    assert error["request_id"] == "trace-0003"
    assert "builtins.RuntimeError" in error["msg"]
    assert 'probes.py", line' in error["msg"]  # the stack frames
    assert "RuntimeError: secret" not in error["msg"]  # never the exception message
    (access,) = _access_lines(records)
    assert (access["status"], access["request_id"]) == (500, "trace-0003")


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
        return port


@pytest.fixture
def server() -> Iterator[tuple[str, subprocess.Popen[str]]]:
    """The probe app under a real uvicorn process, its stdout and stderr merged."""
    port = _free_port()
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "tests.probe_server:app", "--port", str(port)],
        cwd=BACKEND_DIR,
        env=os.environ.copy(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            httpx2.get(f"{base}/api/time", timeout=1)
            break
        except httpx2.TransportError:
            time.sleep(0.1)
    yield base, process
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)


def test_the_server_log_carries_no_exception_message_or_query_string(
    server: tuple[str, subprocess.Popen[str]],
) -> None:
    base, process = server
    response = httpx2.get(f"{base}/api/probe/session/bad-cast", params={"email": EMAIL})
    assert response.status_code == 500
    assert response.headers["x-content-type-options"] == "nosniff"
    process.terminate()
    output, _ = process.communicate(timeout=10)
    assert "bad-cast" in output or "/api/probe/session/bad-cast" in output
    assert EMAIL not in output
    assert "email=" not in output
    assert "127.0.0.1:" not in output.replace(base, "")  # no client address
    assert "Exception in ASGI application" not in output
    assert "sqlstate=22P02" in output  # the failure itself is logged
    records = _records(output)
    assert {record["logger"] for record in records} >= {"tadrij.access", "tadrij.errors"}
