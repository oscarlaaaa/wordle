import re

from fastapi import Request, Response

from middleware.request_logging import RequestLoggingMiddleware
from tests.fixtures.fake_logger import FakeLogger
from tests.fixtures.fake_request import make_request, run_middleware


def send(logger: FakeLogger, status_code: int = 200) -> Response:
    async def call_next(_: Request) -> Response:
        logger.calls.append("handled")
        return Response("ok", status_code)

    return run_middleware(RequestLoggingMiddleware(logger), call_next, make_request("GET", "/health"))


def test_request_and_response_are_logged_around_the_handler():
    logger = FakeLogger()

    send(logger, 404)

    assert logger.calls == [("request", "GET", "/health"), "handled", ("response", "GET", "/health", 404)]


def test_response_has_server_timing_header():
    response = send(FakeLogger())

    assert re.fullmatch(r"app;dur=\d+\.\d", response.headers["Server-Timing"])
