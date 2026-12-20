import asyncio
import re

from fastapi import Request, Response

from middleware.request_logging import RequestLoggingMiddleware
from tests.fixtures.fake_logger import FakeLogger


def send(logger: FakeLogger, status_code: int = 200) -> Response:
    request = Request({"type": "http", "method": "GET", "path": "/health", "headers": [], "query_string": b""})

    async def call_next(_: Request) -> Response:
        logger.calls.append("handled")
        return Response("ok", status_code)

    return asyncio.run(RequestLoggingMiddleware(logger)(request, call_next))


def test_request_and_response_are_logged_around_the_handler():
    logger = FakeLogger()

    send(logger, 404)

    assert logger.calls == [("request", "GET", "/health"), "handled", ("response", "GET", "/health", 404)]


def test_response_has_server_timing_header():
    response = send(FakeLogger())

    assert re.fullmatch(r"app;dur=\d+\.\d", response.headers["Server-Timing"])
