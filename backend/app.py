import os

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from controllers.routes import games_router, router
from logger.uvicorn_logger import UvicornLogger
from middleware.error_logging import ErrorLoggingMiddleware
from middleware.rate_limit import RateLimiter
from middleware.request_logging import RequestLoggingMiddleware
from data.database import DatabaseBusy
from services.game_service import GameNotFound, InvalidGuess


def handle_game_not_found(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=404)


def handle_invalid_guess(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=400)


def handle_database_busy(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=503)


def create_app() -> FastAPI:
    app = FastAPI()
    logger = UvicornLogger()  # to log somewhere else, swap this for another Logger
    # Requests per minute for each IP address
    rate_limit = int(os.environ.get("RATE_LIMIT", "60"))
    # Added before CORS so CORS wraps it, and the UI can read 429 responses
    app.add_middleware(BaseHTTPMiddleware, dispatch=RateLimiter(limit=rate_limit, window_seconds=60))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Added after the others so it wraps them and sees every response
    app.add_middleware(BaseHTTPMiddleware, dispatch=ErrorLoggingMiddleware(logger))
    # Added last so its time covers everything else
    app.add_middleware(BaseHTTPMiddleware, dispatch=RequestLoggingMiddleware(logger))
    app.add_exception_handler(GameNotFound, handle_game_not_found)
    app.add_exception_handler(InvalidGuess, handle_invalid_guess)
    app.add_exception_handler(DatabaseBusy, handle_database_busy)
    app.include_router(router)
    app.include_router(games_router)
    return app


def start_server(app: FastAPI) -> None:
    # Our own Logger records each request, so uvicorn's request line is turned off
    uvicorn.run(app, host="0.0.0.0", port=8000, access_log=False)
