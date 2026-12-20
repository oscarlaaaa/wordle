import asyncio
from collections.abc import Awaitable, Callable, Coroutine
from typing import Any

from fastapi import Request, Response

CallNext = Callable[[Request], Awaitable[Response]]
Middleware = Callable[[Request, CallNext], Coroutine[Any, Any, Response]]


def make_request(method="POST", path="/games", ip="1.2.3.4") -> Request:
    """A bare HTTP request, as middleware and loggers receive it."""
    scope = {"type": "http", "method": method, "path": path, "headers": [], "query_string": b"", "client": (ip, 1234)}
    return Request(scope)


def respond_with(response: Response) -> CallNext:
    """A stand-in for the rest of the app that answers every request with `response`."""

    async def call_next(_: Request) -> Response:
        return response

    return call_next


def run_middleware(middleware: Middleware, call_next: CallNext, request: Request | None = None) -> Response:
    """Run a middleware once, with call_next standing in for the rest of the app."""
    return asyncio.run(middleware(request or make_request(), call_next))
