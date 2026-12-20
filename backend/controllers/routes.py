from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services import game_service
from services.game_service import Game

router = APIRouter()  # health and root, kept outside /api/v1
games_router = APIRouter(prefix="/api/v1")


class NewGame(BaseModel):
    length: int = Field(ge=5, le=8)


class Guess(BaseModel):
    word: str
    guess_number: int  # must be the game's next guess: 1 for the first, and so on


@router.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello World"}


@router.get("/health")
def health_check() -> dict[str, str]:
    if not game_service.is_database_ready():
        raise HTTPException(503, "Database unavailable")
    return {"status": "healthy"}


@games_router.post("/games")
def create_game(body: NewGame) -> Game:
    return game_service.create_game(body.length)


@games_router.get("/games/{game_id}")
def get_game(game_id: str) -> Game:
    return game_service.get_game(game_id)


@games_router.post("/games/{game_id}/guesses")
def submit_guess(game_id: str, body: Guess) -> Game:
    return game_service.submit_guess(game_id, body.word, body.guess_number)
