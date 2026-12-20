from fastapi import Request
from fastapi.responses import JSONResponse


class GameNotFound(Exception):
    """Raised when no game has the requested id."""


def handle_game_not_found(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=404)
