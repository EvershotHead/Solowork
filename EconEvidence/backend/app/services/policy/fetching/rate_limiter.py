"""PolicyRateLimiter – async rate limiter for policy source requests."""

from __future__ import annotations

import asyncio
import time


class PolicyRateLimiter:
    """Token-bucket style rate limiter for policy source HTTP requests.

    Ensures that no more than *requests_per_minute* requests are made within
    any 60-second window.
    """

    def __init__(self, requests_per_minute: int = 20) -> None:
        self.requests_per_minute = requests_per_minute
        self._min_interval: float = 60.0 / requests_per_minute if requests_per_minute > 0 else 0.0
        self._last_request_time: float = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until a request slot is available.

        Call this before making an HTTP request to respect the rate limit.
        """
        if self._min_interval <= 0:
            return

        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_request_time
            wait_time = self._min_interval - elapsed

            if wait_time > 0:
                await asyncio.sleep(wait_time)

            self._last_request_time = time.monotonic()
