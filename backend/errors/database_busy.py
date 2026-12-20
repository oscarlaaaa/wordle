from fastapi import Request
from fastapi.responses import JSONResponse


class DatabaseBusy(Exception):
    """Raised when the database stays locked for too long."""


def handle_database_busy(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=503)
