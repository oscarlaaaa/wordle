import math
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse


class RateLimiter:
    """Allow each IP address `limit` requests per window, then answer 429.

    Counts are kept in memory, so they reset on restart and each server process
    counts separately. All counts reset together when a window ends, which keeps
    memory from growing.
    """

    def __init__(self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self.clock = clock
        self.window_start = clock()
        self.counts: defaultdict[str, int] = defaultdict(int)

    async def __call__(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        now = self.clock()
        if now - self.window_start >= self.window_seconds:
            self.window_start = now
            self.counts.clear()

        ip = request.client.host if request.client else "unknown"
        self.counts[ip] += 1
        if self.counts[ip] > self.limit:
            retry_after = math.ceil(self.window_start + self.window_seconds - now)
            return JSONResponse(
                {"detail": "Too many requests, try again shortly"},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )
        return await call_next(request)
