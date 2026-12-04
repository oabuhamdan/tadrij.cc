"""Rate limits for write routes (README.md "rate limits on public write endpoints").

`rate_limit(bucket, per_minute)` is a route dependency. Each request adds one hit to the
`rate_limit_counter` row of (bucket, client key, current app-clock minute) in a single upsert
committed on its own, so failed requests count too and every worker shares the count. Above
the limit the request gets 429 `rate_limited` with `Retry-After`. The client key is an HMAC
of the client address, never the address itself (README.md "no personal data").
"""

import hashlib
import hmac
import math
from collections.abc import Callable
from datetime import datetime, timedelta

from fastapi import Request
from sqlalchemy import Connection, Engine, delete
from sqlalchemy.dialects.postgresql import insert

from app.core import clock
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import Settings

MAX_BUCKET_LENGTH = 64
KEEP_ROWS_FOR = timedelta(days=1)
CLEANUP_EVERY = timedelta(minutes=1)
UNKNOWN_CLIENT = "unknown"

KeyFunction = Callable[[Request], str]


def client_address(request: Request) -> str:
    """The client's address: the last `X-Forwarded-For` hop behind the deploy proxy
    (`TRUST_PROXY_HEADERS`), otherwise the socket peer."""
    settings: Settings = request.app.state.settings
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
        if hops:
            return hops[-1]
    return request.client.host if request.client else UNKNOWN_CLIENT


def _client_key(secret_key: str, value: str) -> str:
    """HMAC-SHA256 of `value`: stable per client, useless to anyone without the secret."""
    return hmac.new(secret_key.encode(), value.encode(), hashlib.sha256).hexdigest()


def _window_start(now: datetime) -> datetime:
    return now.replace(second=0, microsecond=0)


def _record_hit(engine: Engine, bucket: str, client_key: str, window: datetime) -> int:
    """Add one hit and return the window's total, in one round trip, committed at once."""
    statement = (
        insert(RateLimitCounter)
        .values(bucket=bucket, client_key=client_key, window_start=window, hits=1)
        .on_conflict_do_update(
            index_elements=["bucket", "client_key", "window_start"],
            set_={"hits": RateLimitCounter.hits + 1},
        )
        .returning(RateLimitCounter.hits)
    )
    with engine.begin() as connection:
        hits = connection.scalar(statement)
        _CLEANUP.maybe_run(connection, window)
    return int(hits or 0)


class _Cleanup:
    """Deletes counters older than a day, at most once a minute per process."""

    def __init__(self) -> None:
        self.last_run: datetime | None = None

    def maybe_run(self, connection: Connection, now: datetime) -> None:
        if self.last_run is not None and now - self.last_run < CLEANUP_EVERY:
            return
        self.last_run = now
        cutoff = now - KEEP_ROWS_FOR
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.window_start < cutoff))


_CLEANUP = _Cleanup()


def rate_limit(
    bucket: str, per_minute: int | None = None, key: KeyFunction = client_address
) -> Callable[[Request], None]:
    """A dependency allowing `per_minute` requests per client per app-clock minute in `bucket`.

    `per_minute` defaults to `RATE_LIMIT_WRITES_PER_MINUTE`; `key` names the client (the
    address by default; item 3's login throttling passes its own).
    """
    if not 0 < len(bucket) <= MAX_BUCKET_LENGTH:
        raise ValueError(f"rate limit bucket must be 1 to {MAX_BUCKET_LENGTH} characters")
    if per_minute is not None and per_minute < 1:
        raise ValueError("per_minute must be at least 1")

    def check_rate_limit(request: Request) -> None:
        settings: Settings = request.app.state.settings
        limit = per_minute or settings.rate_limit_writes_per_minute
        enforce_limit(request, bucket, key(request), limit)

    return check_rate_limit


def enforce_limit(request: Request, bucket: str, value: str, per_minute: int) -> None:
    """Count one hit for `value` (HMAC-keyed) in `bucket`; 429 `rate_limited` over `per_minute`.

    For limits whose key or limit is known only inside the route (item 3: per-email sign-in).
    """
    settings: Settings = request.app.state.settings
    now = clock.now()
    window = _window_start(now)
    client_key = _client_key(settings.secret_key, value)
    if _record_hit(request.app.state.engine, bucket, client_key, window) <= per_minute:
        return
    retry_after = math.ceil((window + timedelta(minutes=1) - now).total_seconds())
    raise ApiError(
        429,
        "rate_limited",
        "Too many requests. Try again later.",
        headers={"Retry-After": str(max(retry_after, 1))},
    )
