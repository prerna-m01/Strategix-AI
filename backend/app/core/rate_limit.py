"""Small in-memory rate limiters for login attempts and AI questions.

Counts live in this process only: they reset on restart and are not
shared between instances. That fits the single-instance deployment
(render.yaml); a multi-instance deployment would need a shared store
such as Redis.
"""

import math
import threading
import time
from collections import deque


class SlidingWindowLimiter:
    """Allows at most `limit` events per key in any `window_seconds`."""

    def __init__(self, limit: int, window_seconds: float):
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> deque[float]:
        events = self._events.setdefault(key, deque())
        while events and events[0] <= now - self.window_seconds:
            events.popleft()
        return events

    def retry_after(self, key: str) -> int:
        """Seconds until `key` may act again; 0 if it may act now."""
        now = time.monotonic()
        with self._lock:
            events = self._recent(key, now)
            if len(events) < self.limit:
                return 0
            return max(1, math.ceil(events[0] + self.window_seconds - now))

    def record(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._recent(key, now).append(now)

    def hit(self, key: str) -> int:
        """Records one event if allowed. Returns 0 when allowed, otherwise
        the seconds to wait (and records nothing)."""
        now = time.monotonic()
        with self._lock:
            events = self._recent(key, now)
            if len(events) >= self.limit:
                return max(1, math.ceil(events[0] + self.window_seconds - now))
            events.append(now)
            return 0

    def clear(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._events.clear()
            else:
                self._events.pop(key, None)
