from __future__ import annotations

import time
from collections import defaultdict, deque


class RateLimiter:
    """
    In-memory sliding-window limiter keyed by client id.

    Good enough for a single-process deployment; use Redis for multiple workers.
    """

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, now: float | None = None) -> float:
        """Record a hit and return 0, or return seconds to wait if the limit is reached."""
        if self.max_requests <= 0:
            return 0.0
        now = time.monotonic() if now is None else now
        hits = self._hits[key]
        while hits and now - hits[0] >= self.window_seconds:
            hits.popleft()
        if len(hits) >= self.max_requests:
            return self.window_seconds - (now - hits[0])
        hits.append(now)
        return 0.0
