"""Small per-process request throttles for public and authentication endpoints.

This is a defence-in-depth control for a single backend process. For multi-worker or
multi-instance deployments, replace the in-memory store with a shared Redis/Valkey
rate limiter so all workers enforce the same limits.
"""

import asyncio
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()
        self._checks = 0

    async def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        async with self._lock:
            self._checks += 1
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                retry_after = max(1, int(window_seconds - (now - events[0])))
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Please wait before trying again.",
                    headers={"Retry-After": str(retry_after)},
                )
            events.append(now)
            if self._checks % 256 == 0:
                stale_keys = [
                    stored_key
                    for stored_key, stored_events in self._events.items()
                    if not stored_events or stored_events[-1] <= cutoff
                ]
                for stale_key in stale_keys:
                    if stale_key != key:
                        self._events.pop(stale_key, None)


limiter = SlidingWindowLimiter()


def client_key(request: Request, scope: str) -> str:
    """Use the direct peer address; do not trust arbitrary X-Forwarded-For headers."""
    host = request.client.host if request.client else "unknown"
    return f"{scope}:{host}"


async def limit_login(request: Request) -> None:
    await limiter.check(client_key(request, "login"), limit=5, window_seconds=15 * 60)


async def limit_public_enquiry(request: Request) -> None:
    await limiter.check(client_key(request, "public-enquiry"), limit=5, window_seconds=10 * 60)
