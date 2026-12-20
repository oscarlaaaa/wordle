import uuid
from typing import Literal, TypedDict

from data.sqlite_database import SqliteDatabase as Database  # to swap databases, change this line
from errors.game_not_found import GameNotFound
from errors.invalid_guess import InvalidGuess
from errors.no_words_available import NoWordsAvailable

Feedback = Literal["correct", "misplaced", "incorrect"]
Status = Literal["playing", "won", "lost"]


class ScoredGuess(TypedDict):
    word: str
    feedback: list[Feedback]


class Game(TypedDict):
    id: str
    length: int
    max_guesses: int
    status: Status
    guesses: list[ScoredGuess]
    answer: str | None  # only sent once the game is over


def is_database_ready() -> bool:
    try:
        with Database.transaction() as db:
            return db.is_ready()
    except Exception:  # e.g. the database file is missing or can't be opened
        return False


def create_game(length: int) -> Game:
    game_id = uuid.uuid4().hex  # 32 characters, no hyphens
    with Database.transaction() as db:
        answer = db.get_random_word(length)
        if answer is None:
            raise NoWordsAvailable(f"No {length}-letter words are available")
        db.create_game(game_id, answer, max_guesses=length + 1)
        return _read_game(db, game_id)


def get_game(game_id: str) -> Game:
    with Database.transaction() as db:
        return _read_game(db, game_id)


def submit_guess(game_id: str, word: str, guess_number: int) -> Game:
    word = word.lower()
    with Database.transaction() as db:
        game = _read_game(db, game_id)
        # The same guess sent again, e.g. a retry after its response was lost: it was already
        # saved, so answer as if it had just been made instead of rejecting it
        if 1 <= guess_number <= len(game["guesses"]) and game["guesses"][guess_number - 1]["word"] == word:
            return game
        if game["status"] != "playing":
            raise InvalidGuess("Game is over")
        # Rejects requests made from stale state, such as a different guess for a turn already taken
        expected = len(game["guesses"]) + 1
        if guess_number != expected:
            raise InvalidGuess(f"Expected guess number {expected}")
        if len(word) != game["length"]:
            raise InvalidGuess(f"Guess must be {game['length']} letters")
        if not db.is_word(word):
            raise InvalidGuess("Not a valid word")
        db.add_guess(game_id, guess_number, word)
        return _read_game(db, game_id)


def _read_game(db: Database, game_id: str) -> Game:
    stored = db.get_game(game_id)
    if stored is None:
        raise GameNotFound("Game not found")
    answer, max_guesses = stored
    words = db.get_guesses(game_id)
    status: Status
    if answer in words:
        status = "won"
    elif len(words) >= max_guesses:
        status = "lost"
    else:
        status = "playing"
    return {
        "id": game_id,
        "length": len(answer),
        "max_guesses": max_guesses,
        "status": status,
        "guesses": [{"word": w, "feedback": _score(w, answer)} for w in words],
        "answer": None if status == "playing" else answer,
    }


def _score(guess: str, answer: str) -> list[Feedback]:
    feedback: list[Feedback] = ["correct" if g == a else "incorrect" for g, a in zip(guess, answer)]
    unmatched = [a for g, a in zip(guess, answer) if g != a]
    for i, letter in enumerate(guess):
        if feedback[i] == "incorrect" and letter in unmatched:
            feedback[i] = "misplaced"
            unmatched.remove(letter)
    return feedback
