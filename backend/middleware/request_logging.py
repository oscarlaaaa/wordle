import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from logger.logger import Logger


class RequestLoggingMiddleware:
    """Log each request when it arrives and when its response is ready, with how long it
    took. The time is also sent in a Server-Timing header (shown in the browser dev
    tools' Network tab)."""

    def __init__(self, logger: Logger) -> None:
        self.logger = logger

    async def __call__(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        self.logger.on_request(request)
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["Server-Timing"] = f"app;dur={duration_ms:.1f}"
        self.logger.on_response(request, response.status_code, duration_ms)
        return response
