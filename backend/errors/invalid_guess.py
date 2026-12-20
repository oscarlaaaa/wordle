from fastapi import Request
from fastapi.responses import JSONResponse


class InvalidGuess(Exception):
    """Raised when a guess can't be accepted, such as a non-word or a guess after the game is over."""


def handle_invalid_guess(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=400)
