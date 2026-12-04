"""The web server's CSP gains Google Analytics hosts only when GA_MEASUREMENT_ID is set (ADR 0013).

Runs the POSIX script the nginx image renders its headers with, as the Vitest suite
`frontend/csp.nginx.test.ts` does for the media hosts.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "frontend" / "nginx" / "security-headers.sh"
BASE_ENV = {
    "PATH": os.environ["PATH"],
    "MEDIA_BASE_URL": "https://picsum.photos",
    "MEDIA_ALLOWED_HOSTS": "www.youtube-nocookie.com",
}
GOOGLE_HOSTS = ("googletagmanager.com", "google-analytics.com", "analytics.google.com")


def render(**env: str) -> subprocess.CompletedProcess[str]:
    """Run the header script with the media settings plus `env`."""
    return subprocess.run(
        ["sh", str(SCRIPT)],
        env={**BASE_ENV, **env},
        capture_output=True,
        text=True,
        check=False,
    )


def csp_of(result: subprocess.CompletedProcess[str]) -> dict[str, str]:
    """The Content-Security-Policy directives as {name: sources}."""
    assert result.returncode == 0, result.stderr
    match = re.search(r'add_header Content-Security-Policy "([^"]*)" always;', result.stdout)
    assert match
    return dict(part.split(" ", 1) for part in match.group(1).split("; "))


def test_the_policy_has_no_google_host_while_the_id_is_empty() -> None:
    for env in ({}, {"GA_MEASUREMENT_ID": ""}):
        result = render(**env)
        assert not any(host in result.stdout for host in GOOGLE_HOSTS)
        directives = csp_of(result)
        assert directives["script-src"] == "'self'"
        assert directives["connect-src"] == "'self'"
        assert (
            directives["img-src"]
            == "'self' data: https://picsum.photos https://www.youtube-nocookie.com"
        )


def test_the_policy_allows_google_in_script_connect_and_image_only_when_the_id_is_set() -> None:
    plain = csp_of(render())
    on = csp_of(render(GA_MEASUREMENT_ID="G-ABCDEF1234"))
    assert "https://www.googletagmanager.com" in on["script-src"]
    assert "https://www.googletagmanager.com" in on["connect-src"]
    assert "https://*.google-analytics.com" in on["connect-src"]
    assert "https://*.analytics.google.com" in on["connect-src"]
    assert on["script-src"].startswith("'self' ")
    assert "'unsafe-inline'" not in on["script-src"]
    assert plain["img-src"] in on["img-src"]
    assert "https://*.google-analytics.com" in on["img-src"]
    assert "https://*.googletagmanager.com" in on["img-src"]
    others = set(plain) - {"script-src", "connect-src", "img-src"}
    assert {name: on[name] for name in others} == {name: plain[name] for name in others}


@pytest.mark.parametrize(
    "bad",
    ["UA-1234-1", "g-abcdef12", "G-ABC", 'G-ABCDEF12" always; x', "G-ABCDEF12 ", "G-ABCDEF12\n"],
)
def test_a_malformed_id_stops_the_web_container(bad: str) -> None:
    result = render(GA_MEASUREMENT_ID=bad)
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.startswith("tadrij-web: GA_MEASUREMENT_ID")
