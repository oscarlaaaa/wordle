import os

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from controllers.routes import games_router, router
from errors.database_busy import DatabaseBusy, handle_database_busy
from errors.game_not_found import GameNotFound, handle_game_not_found
from errors.invalid_guess import InvalidGuess, handle_invalid_guess
from errors.no_words_available import NoWordsAvailable, handle_no_words_available
from logger.uvicorn_logger import UvicornLogger
from middleware.error_logging import ErrorLoggingMiddleware
from middleware.rate_limit import RateLimiter
from middleware.request_logging import RequestLoggingMiddleware
from middleware.unhandled_error import UnhandledErrorMiddleware


def create_app() -> FastAPI:
    app = FastAPI()
    logger = UvicornLogger()  # to log somewhere else, swap this for another Logger
    # Requests per minute for each IP address
    rate_limit = int(os.environ.get("RATE_LIMIT", "60"))
    # Origins (scheme, host and port) whose pages may call the API, separated by commas
    cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
    allowed_origins = [origin.strip() for origin in cors_origins.split(",") if origin.strip()]
    # Added first so it sits inside the others: CORS and the logging middleware then see
    # a normal 500 response instead of an exception
    app.add_middleware(BaseHTTPMiddleware, dispatch=UnhandledErrorMiddleware(logger))
    # Added before CORS so CORS wraps it, and the UI can read 429 responses
    app.add_middleware(BaseHTTPMiddleware, dispatch=RateLimiter(limit=rate_limit, window_seconds=60))
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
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
    app.add_exception_handler(NoWordsAvailable, handle_no_words_available)
    app.include_router(router)
    app.include_router(games_router)
    return app


def start_server(app: FastAPI) -> None:
    # Our own Logger records each request, so uvicorn's request line is turned off
    uvicorn.run(app, host="0.0.0.0", port=8000, access_log=False)
