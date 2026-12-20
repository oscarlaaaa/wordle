import logging

from fastapi import Request

from logger.uvicorn_logger import UvicornLogger


def test_writes_one_line_per_event(caplog):
    request = Request(
        {"type": "http", "method": "POST", "path": "/games", "headers": [], "query_string": b"", "client": ("1.2.3.4", 5)}
    )
    logger = UvicornLogger(logging.getLogger("test"))

    with caplog.at_level(logging.INFO, logger="test"):
        logger.on_request(request)
        logger.on_error(request, 404, '{"detail":"Game not found"}')
        logger.on_response(request, 404, 2.345)

    assert caplog.messages == [
        "--> POST /games from 1.2.3.4",
        '404 POST /games: {"detail":"Game not found"}',
        "<-- 404 POST /games 2.3ms",
    ]


def test_exception_is_logged_as_an_error_with_its_traceback(caplog):
    request = Request({"type": "http", "method": "POST", "path": "/games", "headers": [], "query_string": b""})
    logger = UvicornLogger(logging.getLogger("test"))
    error = RuntimeError("boom")

    with caplog.at_level(logging.INFO, logger="test"):
        logger.on_exception(request, error)

    [record] = caplog.records
    assert record.levelno == logging.ERROR
    assert record.getMessage() == "Unhandled error in POST /games"
    assert record.exc_info[1] is error
