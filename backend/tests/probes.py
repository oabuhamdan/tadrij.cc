"""Probe routes that exercise shared behaviour no product endpoint covers yet.

Passed to the app factory through `extra_routers` (tests only).
"""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text

from app.core.access import public
from app.core.clock import now
from app.core.db import SessionDep
from app.core.media import AllowedHostUrl, HttpsUrl, embed_url_allowed, media_url
from app.core.models import RateLimitCounter
from app.core.pagination import Page, PageParams
from app.core.rate_limit import rate_limit

probe_router = APIRouter(prefix="/probe", dependencies=[Depends(public)])


class Profile(BaseModel):
    name: str = Field(min_length=2, max_length=10)


class ProbeBody(BaseModel):
    profile: Profile
    age: int = Field(ge=0, le=150)
    colour: Literal["red", "green"]


@probe_router.get("/boom")
def boom() -> None:
    raise RuntimeError("secret internals: connection string and stack")


@probe_router.post("/validate")
def validate(body: ProbeBody) -> dict[str, str]:
    return {"name": body.profile.name}


@probe_router.get("/search")
def search(
    q: Annotated[str, Query(max_length=5)],
    kind: Annotated[Literal["path", "course"], Query()] = "path",
) -> dict[str, str]:
    return {"q": q, "kind": kind}


@probe_router.get("/numbers")
def numbers(page: Annotated[PageParams, Depends()]) -> Page[int]:
    values = list(range(250))
    window = values[page.offset : page.offset + page.limit]
    return Page[int](items=window, total=len(values), limit=page.limit, offset=page.offset)


@probe_router.get("/counters/write")
def write_counter(session: SessionDep) -> dict[str, int]:
    """A GET that writes, so this probe stays independent of CSRF (feature 2)."""
    session.add(RateLimitCounter(bucket="probe", client_key="k", window_start=now(), hits=1))
    session.flush()
    return {"count": _count(session)}


@probe_router.get("/counters/count")
def count_counters(session: SessionDep) -> dict[str, int]:
    return {"count": _count(session)}


def _count(session: SessionDep) -> int:
    """The probe's own rows; real counters (account writes) commit on their own connection."""
    query = (
        select(func.count()).select_from(RateLimitCounter).where(RateLimitCounter.bucket == "probe")
    )
    return session.scalar(query) or 0


REAL_SESSION_BUCKET = "real-session"
EmailQuery = Annotated[str, Query(max_length=254)]


@probe_router.get("/session/write")
def write_and_succeed(session: SessionDep) -> dict[str, str]:
    """Writes one counter row; the real session dependency commits it."""
    session.add(_real_session_row())
    return {"written": "yes"}


@probe_router.get("/session/write-then-fail")
def write_and_fail(session: SessionDep) -> None:
    """Writes (and flushes) one counter row, then fails; the session must roll it back."""
    session.add(_real_session_row())
    session.flush()
    raise RuntimeError("failure after a write")


@probe_router.get("/session/slow")
def slow_statement(session: SessionDep, email: EmailQuery) -> None:
    """Runs past the statement timeout with a bound value that must stay out of the logs."""
    session.execute(text("SELECT pg_sleep(7), :email"), {"email": email})


@probe_router.get("/session/bad-cast")
def bad_cast(session: SessionDep, email: EmailQuery) -> None:
    """A database error whose server message echoes the bound value."""
    session.execute(text("SELECT CAST(:email AS integer)"), {"email": email})


def _real_session_row() -> RateLimitCounter:
    return RateLimitCounter(bucket=REAL_SESSION_BUCKET, client_key="k", window_start=now(), hits=1)


@probe_router.post("/write")
@probe_router.put("/write")
@probe_router.patch("/write")
@probe_router.delete("/write")
def write() -> dict[str, str]:
    """A state-changing route with no body, for the CSRF checks."""
    return {"written": "yes"}


@probe_router.post("/body-size")
async def body_size(request: Request) -> dict[str, int]:
    """Reads the whole body and reports its length (request size limit)."""
    return {"bytes": len(await request.body())}


RATE_LIMIT_BUCKET = "probe-rate"
RATE_LIMIT_PER_MINUTE = 3


@probe_router.get(
    "/limited", dependencies=[Depends(rate_limit(RATE_LIMIT_BUCKET, RATE_LIMIT_PER_MINUTE))]
)
def limited() -> dict[str, str]:
    return {"ok": "yes"}


@probe_router.get("/limited-default", dependencies=[Depends(rate_limit("probe-rate-default"))])
def limited_default() -> dict[str, str]:
    return {"ok": "yes"}


class LinkBody(BaseModel):
    link: HttpsUrl
    video: Annotated[HttpsUrl, AllowedHostUrl("www.YouTube-nocookie.com")] | None = None


@probe_router.post("/links")
def links(body: LinkBody) -> dict[str, str | None]:
    return {"link": body.link, "video": body.video}


@probe_router.get("/media")
def media(stored: Annotated[str, Query(max_length=2048)]) -> dict[str, str]:
    """`media_url` of a stored value (a bad stored value is a 500, as a data bug)."""
    return {"url": media_url(stored)}


@probe_router.get("/embed")
def embed(url: Annotated[str, Query(max_length=2048)]) -> dict[str, bool]:
    return {"allowed": embed_url_allowed(url)}


@probe_router.get("/log")
def log_line() -> dict[str, str]:
    """Writes one application log record during the request."""
    logging.getLogger("tadrij.probe").info("probe says hello")
    return {"logged": "yes"}


unguarded_router = APIRouter(prefix="/unguarded")


@unguarded_router.get("/open")
def open_route() -> dict[str, str]:
    return {"ok": "yes"}
