import asyncio

from fastapi import Request, Response

from middleware.rate_limit import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make_request(ip: str = "1.1.1.1") -> Request:
    return Request({"type": "http", "client": (ip, 1234), "headers": []})


async def ok(request: Request) -> Response:
    return Response("ok")


def send(limiter: RateLimiter, ip: str = "1.1.1.1") -> int:
    return asyncio.run(limiter(make_request(ip), ok)).status_code


def test_allows_up_to_the_limit_then_blocks():
    limiter = RateLimiter(limit=3, window_seconds=60, clock=FakeClock())

    assert [send(limiter) for _ in range(4)] == [200, 200, 200, 429]


def test_blocked_response_says_when_to_retry():
    clock = FakeClock()
    limiter = RateLimiter(limit=1, window_seconds=60, clock=clock)
    send(limiter)
    clock.now = 45

    response = asyncio.run(limiter(make_request(), ok))

    assert response.headers["Retry-After"] == "15"


def test_each_ip_has_its_own_limit():
    limiter = RateLimiter(limit=1, window_seconds=60, clock=FakeClock())

    assert send(limiter, "1.1.1.1") == 200
    assert send(limiter, "2.2.2.2") == 200
    assert send(limiter, "1.1.1.1") == 429


def test_limit_resets_after_the_window():
    clock = FakeClock()
    limiter = RateLimiter(limit=1, window_seconds=60, clock=clock)
    send(limiter)
    assert send(limiter) == 429

    clock.now = 60

    assert send(limiter) == 200
