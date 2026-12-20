import asyncio

from fastapi import Request, Response

from middleware.unhandled_error import UnhandledErrorMiddleware
from tests.fixtures.fake_logger import FakeLogger

ERROR = RuntimeError("boom")


def send(logger: FakeLogger, error: Exception | None = None) -> Response:
    request = Request({"type": "http", "method": "POST", "path": "/games", "headers": [], "query_string": b""})

    async def call_next(_: Request) -> Response:
        if error:
            raise error
        return Response("ok")

    return asyncio.run(UnhandledErrorMiddleware(logger)(request, call_next))


def test_exception_becomes_a_json_500():
    response = send(FakeLogger(), ERROR)

    assert response.status_code == 500
    assert response.body == b'{"detail":"Internal server error"}'


def test_exception_is_passed_to_the_logger():
    logger = FakeLogger()

    send(logger, ERROR)

    assert logger.calls == [("exception", "POST", "/games", ERROR)]


def test_response_without_an_exception_is_passed_on_unchanged():
    logger = FakeLogger()

    response = send(logger)

    assert response.body == b"ok"
    assert logger.calls == []
