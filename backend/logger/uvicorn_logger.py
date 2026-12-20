import logging

from fastapi import Request

from logger.logger import Logger


class UvicornLogger(Logger):
    """Logs at INFO level, and uncaught exceptions at ERROR level with their traceback.
    The default logger is uvicorn's own, which uvicorn has already set up, so these lines
    appear alongside its output."""

    def __init__(self, logger: logging.Logger = logging.getLogger("uvicorn.error")) -> None:
        self.logger = logger

    def on_request(self, request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        self.logger.info("--> %s %s from %s", request.method, request.url.path, client)

    def on_response(self, request: Request, status_code: int, duration_ms: float) -> None:
        self.logger.info("<-- %s %s %s %.1fms", status_code, request.method, request.url.path, duration_ms)

    def on_error(self, request: Request, status_code: int, body: str) -> None:
        self.logger.info("%s %s %s: %s", status_code, request.method, request.url.path, body)

    def on_exception(self, request: Request, error: Exception) -> None:
        self.logger.error("Unhandled error in %s %s", request.method, request.url.path, exc_info=error)
