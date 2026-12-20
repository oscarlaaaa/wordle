from logger.logger import Logger


class FakeLogger(Logger):
    """Records each call instead of logging it."""

    def __init__(self):
        self.calls = []

    def on_request(self, request):
        self.calls.append(("request", request.method, request.url.path))

    def on_response(self, request, status_code, duration_ms):
        self.calls.append(("response", request.method, request.url.path, status_code))

    def on_error(self, request, status_code, body):
        self.calls.append(("error", request.method, request.url.path, status_code, body))

    def on_exception(self, request, error):
        self.calls.append(("exception", request.method, request.url.path, error))
