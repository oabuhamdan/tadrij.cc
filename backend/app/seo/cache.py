"""A small in-process cache with a time to live, on the app clock (so tests advance it)."""

import threading
from datetime import datetime, timedelta


class TtlCache[V]:
    """Values kept for `ttl`, at most `max_entries` of them (the oldest goes first)."""

    def __init__(self, ttl: timedelta, max_entries: int) -> None:
        self._ttl = ttl
        self._max_entries = max_entries
        self._entries: dict[object, tuple[datetime, V]] = {}
        self._lock = threading.Lock()

    def get(self, key: object, now: datetime) -> V | None:
        """The value stored under `key` if it is still fresh at `now`."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None or entry[0] <= now:
                return None
            return entry[1]

    def get_stale(self, key: object) -> V | None:
        """The value under `key` even if it has expired (a fallback when a refresh fails)."""
        with self._lock:
            entry = self._entries.get(key)
            return None if entry is None else entry[1]

    def put(self, key: object, value: V, now: datetime, ttl: timedelta | None = None) -> None:
        """Store `value` for `ttl` (default: the cache's); evict the oldest beyond the cap."""
        with self._lock:
            self._entries.pop(key, None)
            self._entries[key] = (now + (ttl or self._ttl), value)
            while len(self._entries) > self._max_entries:
                del self._entries[next(iter(self._entries))]
