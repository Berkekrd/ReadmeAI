from __future__ import annotations

import time
from collections import OrderedDict


class TTLCache:
    """Small in-memory LRU cache with per-entry expiry."""

    def __init__(self, ttl_seconds: float, max_entries: int = 256) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._data: OrderedDict[str, tuple[float, str]] = OrderedDict()

    def get(self, key: str, now: float | None = None) -> str | None:
        entry = self._data.get(key)
        if entry is None:
            return None
        now = time.monotonic() if now is None else now
        expires_at, value = entry
        if now >= expires_at:
            del self._data[key]
            return None
        self._data.move_to_end(key)
        return value

    def set(self, key: str, value: str, now: float | None = None) -> None:
        if self.ttl_seconds <= 0:
            return
        now = time.monotonic() if now is None else now
        self._data[key] = (now + self.ttl_seconds, value)
        self._data.move_to_end(key)
        while len(self._data) > self.max_entries:
            self._data.popitem(last=False)
