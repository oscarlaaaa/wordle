from fastapi import Response

from middleware.rate_limit import RateLimiter
from tests.fixtures.fake_request import make_request, respond_with, run_middleware


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def send(limiter: RateLimiter, ip: str = "1.1.1.1") -> Response:
    return run_middleware(limiter, respond_with(Response("ok")), make_request(ip=ip))


def test_allows_up_to_the_limit_then_blocks():
    limiter = RateLimiter(limit=3, window_seconds=60, clock=FakeClock())

    assert [send(limiter).status_code for _ in range(4)] == [200, 200, 200, 429]


def test_blocked_response_says_when_to_retry():
    clock = FakeClock()
    limiter = RateLimiter(limit=1, window_seconds=60, clock=clock)
    send(limiter)
    clock.now = 45

    response = send(limiter)

    assert response.headers["Retry-After"] == "15"


def test_each_ip_has_its_own_limit():
    limiter = RateLimiter(limit=1, window_seconds=60, clock=FakeClock())

    assert send(limiter, "1.1.1.1").status_code == 200
    assert send(limiter, "2.2.2.2").status_code == 200
    assert send(limiter, "1.1.1.1").status_code == 429


def test_limit_resets_after_the_window():
    clock = FakeClock()
    limiter = RateLimiter(limit=1, window_seconds=60, clock=clock)
    send(limiter)
    assert send(limiter).status_code == 429

    clock.now = 60

    assert send(limiter).status_code == 200
