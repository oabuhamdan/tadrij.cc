"""Load check: concurrent clients hit the public and student reads of a running API.

`make load-check SLOT=n` starts a throw-away API and runs this tool against it (prod-audit
feature `load-a11y`). It fails (exit 1) on any 5xx, any 429 or other error on a read, or a p95
above `LOAD_P95_MS` (default 500 ms). Usage: `python -m tools.load_check <base-url>`.
"""

import contextlib
import json
import os
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from http.cookies import SimpleCookie

CLIENTS = 20
DURATION_SECONDS = 10.0
PUBLIC_READS = (
    "/api/health",
    "/api/paths",
    "/api/paths/web-development/map",
    "/api/courses",
    "/api/trainers",
    "/api/live/sessions",
)
STUDENT_READS = ("/api/me/dashboard", "/api/me/roadmap")
STUDENT_EMAIL = "nour@tadrij.example"
REQUEST_TIMEOUT_SECONDS = 10.0


@dataclass
class Results:
    """Latencies in milliseconds and failure descriptions, per endpoint."""

    latencies: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    failures: list[str] = field(default_factory=list)
    deadline: float = 0.0


def percentile(values: list[float], fraction: float) -> float:
    """The nearest-rank percentile of `values` (non-empty), `fraction` in 0..1."""
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]


def send(request: urllib.request.Request) -> tuple[int, bytes, SimpleCookie]:
    """Send `request`; return status (error statuses included), body and any cookies set."""
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            cookies: SimpleCookie = SimpleCookie()
            for header in response.headers.get_all("Set-Cookie") or []:
                cookies.load(header)
            return int(response.status), response.read(), cookies
    except urllib.error.HTTPError as error:
        return error.code, b"", SimpleCookie()


def sign_in_student(base_url: str) -> str:
    """Sign in as the demo student and return the `Cookie` header to send afterwards.

    Cookies are carried by hand: the session cookie is `Secure` and the check talks plain http.
    """
    status, body, csrf_cookies = send(urllib.request.Request(f"{base_url}/api/csrf"))
    token = json.loads(body)["token"]
    jar = {name: morsel.value for name, morsel in csrf_cookies.items()}
    header = "; ".join(f"{name}={value}" for name, value in jar.items())
    credentials = {"email": STUDENT_EMAIL, "password": os.environ["DEMO_ACCOUNT_PASSWORD"]}
    request = urllib.request.Request(
        f"{base_url}/api/auth/sign-in",
        data=json.dumps(credentials).encode(),
        headers={"Content-Type": "application/json", "X-CSRF-Token": token, "Cookie": header},
    )
    status, _, session_cookies = send(request)
    if status != 200:
        raise ValueError(f"sign-in answered HTTP {status}")
    jar.update({name: morsel.value for name, morsel in session_cookies.items()})
    return "; ".join(f"{name}={value}" for name, value in jar.items())


def send_quietly(base_url: str, path: str, cookie: str) -> None:
    """A warm-up read whose outcome is ignored."""
    request = urllib.request.Request(f"{base_url}{path}", headers={"Cookie": cookie})
    with contextlib.suppress(urllib.error.URLError, OSError):
        send(request)


def run_client(
    base_url: str, signed_in: bool, barrier: threading.Barrier, results: Results
) -> None:
    """One client: sign in, warm up, then loop over its endpoint list until the deadline.

    Warm-up is one unrecorded pass over the endpoints, then a barrier so every client starts
    timing together: first requests open database connections and share the CPU with the
    sign-ins' password hashing, which is start-up cost, not steady-state load.
    """
    paths = PUBLIC_READS + (STUDENT_READS if signed_in else ())
    cookie = ""
    try:
        if signed_in:
            cookie = sign_in_student(base_url)
    except (ValueError, KeyError, urllib.error.URLError, OSError) as error:
        results.failures.append(f"sign-in: {type(error).__name__}")
        barrier.abort()
        return
    for path in paths:
        send_quietly(base_url, path, cookie)
    try:
        barrier.wait()
    except threading.BrokenBarrierError:
        return
    turn = 0
    while time.monotonic() < results.deadline:
        path = paths[turn % len(paths)]
        turn += 1
        started = time.monotonic()
        try:
            request = urllib.request.Request(f"{base_url}{path}", headers={"Cookie": cookie})
            status = send(request)[0]
        except (urllib.error.URLError, OSError) as error:
            results.failures.append(f"{path}: {type(error).__name__}")
            continue
        results.latencies[path].append((time.monotonic() - started) * 1000)
        if status != 200:
            results.failures.append(f"{path}: HTTP {status}")


def report(results: Results, p95_limit_ms: float) -> bool:
    """Print count, p50 and p95 per endpoint; True when every check passed."""
    ok = not results.failures
    print(f"{'endpoint':<36}{'count':>8}{'p50 ms':>10}{'p95 ms':>10}")
    for path in PUBLIC_READS + STUDENT_READS:
        times = results.latencies.get(path)
        if not times:
            print(f"{path:<36}{0:>8}")
            ok = False
            continue
        p95 = percentile(times, 0.95)
        print(f"{path:<36}{len(times):>8}{statistics.median(times):>10.1f}{p95:>10.1f}")
        if p95 > p95_limit_ms:
            print(f"FAIL {path}: p95 {p95:.1f} ms is above {p95_limit_ms:.0f} ms")
            ok = False
    for failure in sorted(set(results.failures)):
        print(f"FAIL {failure} x{results.failures.count(failure)}")
    return ok


def run(base_url: str) -> bool:
    """Run the clients (a quarter signed in as the student) and report."""
    results = Results()
    students = CLIENTS // 4

    def set_deadline() -> None:
        results.deadline = time.monotonic() + DURATION_SECONDS

    barrier = threading.Barrier(CLIENTS, action=set_deadline)
    threads = [
        threading.Thread(target=run_client, args=(base_url, n < students, barrier, results))
        for n in range(CLIENTS)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return report(results, float(os.environ.get("LOAD_P95_MS", "500")))


def main() -> None:
    """Entry point: exit 0 when the load check passed, 1 otherwise."""
    if len(sys.argv) != 2:
        sys.exit("usage: python -m tools.load_check <base-url>")
    if not sys.argv[1].startswith("http://"):
        sys.exit("the base URL must start with http://")
    sys.exit(0 if run(sys.argv[1]) else 1)


if __name__ == "__main__":
    main()
