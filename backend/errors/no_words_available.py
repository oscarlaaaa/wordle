from fastapi import Request
from fastapi.responses import JSONResponse


class NoWordsAvailable(Exception):
    """Raised when the word list has no words of the requested length to pick an answer from."""


def handle_no_words_available(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=503)
