from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from logger.logger import Logger


class UnhandledErrorMiddleware:
    """Turn an exception that no exception handler caught into a JSON 500, and pass the
    exception to the logger.

    Without this, the exception reaches Starlette's outermost layer, which answers with a
    plain-text 500 that skips the CORS headers (so the UI can't read it) and the logging
    middleware.
    """

    def __init__(self, logger: Logger) -> None:
        self.logger = logger

    async def __call__(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        try:
            return await call_next(request)
        except Exception as error:
            self.logger.on_exception(request, error)
            return JSONResponse({"detail": "Internal server error"}, status_code=500)
