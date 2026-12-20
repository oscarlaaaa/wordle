import asyncio

from fastapi import Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

from middleware.error_logging import ErrorLoggingMiddleware
from tests.fixtures.fake_logger import FakeLogger


def send(response: Response, logger: FakeLogger) -> Response:
    request = Request({"type": "http", "method": "POST", "path": "/games", "headers": [], "query_string": b""})

    # In the real app, the response from the inner layers arrives as a stream
    async def call_next(_: Request) -> Response:
        return StreamingResponse(iter([response.body]), response.status_code, response.headers)

    return asyncio.run(ErrorLoggingMiddleware(logger)(request, call_next))


def test_error_response_is_passed_to_the_logger():
    logger = FakeLogger()

    send(JSONResponse({"detail": "Not a valid word"}, status_code=400), logger)

    assert logger.calls == [("error", "POST", "/games", 400, '{"detail":"Not a valid word"}')]


def test_successful_response_is_not_logged():
    logger = FakeLogger()

    send(JSONResponse({"ok": True}), logger)

    assert logger.calls == []


def test_error_response_is_passed_on_unchanged():
    original = JSONResponse({"detail": "Too many requests"}, status_code=429, headers={"Retry-After": "15"})

    response = send(original, FakeLogger())

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "15"
    assert response.body == b'{"detail":"Too many requests"}'
