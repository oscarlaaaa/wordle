from abc import ABC, abstractmethod

from fastapi import Request


class Logger(ABC):
    """Everything the app logs about requests. To log somewhere else, write another
    class that implements this and pass it in from create_app() in app.py."""

    @abstractmethod
    def on_request(self, request: Request) -> None:
        """A request has arrived."""

    @abstractmethod
    def on_response(self, request: Request, status_code: int, duration_ms: float) -> None:
        """A response is ready, after duration_ms."""

    @abstractmethod
    def on_error(self, request: Request, status_code: int, body: str) -> None:
        """An error response (status 400 or higher) is ready. body holds the reason."""

    @abstractmethod
    def on_exception(self, request: Request, error: Exception) -> None:
        """A request raised an exception that no exception handler caught. It is answered
        with a 500."""
