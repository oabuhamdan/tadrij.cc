"""One pagination contract for every list endpoint (README.md "pagination on every list")."""

from typing import Annotated

from fastapi import Query
from pydantic import BaseModel

MAX_LIMIT = 100
MAX_OFFSET = 10_000


class PageParams:
    """`?limit=1..100` (default 20) and `?offset=0..10000` (default 0); use with `Depends()`."""

    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 20,
        offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
    ) -> None:
        self.limit = limit
        self.offset = offset


class Page[T](BaseModel):
    """One page of a list: the items, the total count and the window that was asked for."""

    items: list[T]
    total: int
    limit: int
    offset: int
