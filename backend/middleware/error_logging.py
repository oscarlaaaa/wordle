from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from logger.logger import Logger


class ErrorLoggingMiddleware:
    """Pass every response with a status of 400 or higher, and its body (the reason),
    to the logger.

    Crashes reach here as exceptions, not responses, and uvicorn already logs those.
    """

    def __init__(self, logger: Logger) -> None:
        self.logger = logger

    async def __call__(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        if response.status_code < 400:
            return response

        # The body is a stream, so read it once, log it, then send a copy
        body = b"".join([chunk async for chunk in response.body_iterator])  # type: ignore[attr-defined]
        self.logger.on_error(request, response.status_code, body.decode(errors="replace"))
        return Response(body, response.status_code, response.headers)
