from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from typing import NamedTuple


class StoredGame(NamedTuple):
    answer: str
    max_guesses: int


class Database(ABC):
    """Everything the app needs from a database. Use it through transaction():

    with SomeDatabase.transaction() as db:
        db.add_guess(game_id, 1, "crane")
    """

    @classmethod
    @abstractmethod
    def transaction(cls) -> AbstractContextManager["Database"]:
        """Commit on success, roll back on error. What you read must stay true until
        the transaction ends, so two guesses on one game can't overlap."""

    @abstractmethod
    def is_ready(self) -> bool:
        """Whether the database can be used: its tables exist and it has words."""

    @abstractmethod
    def get_random_word(self, length: int) -> str | None:
        """Return None if there are no words of that length."""

    @abstractmethod
    def is_word(self, word: str) -> bool: ...

    @abstractmethod
    def create_game(self, game_id: str, answer: str, max_guesses: int) -> None: ...

    @abstractmethod
    def get_game(self, game_id: str) -> StoredGame | None:
        """Return None if the game doesn't exist."""

    @abstractmethod
    def get_guesses(self, game_id: str) -> list[str]:
        """Return guessed words in order of position, first guess first."""

    @abstractmethod
    def add_guess(self, game_id: str, position: int, word: str) -> None:
        """Save a guess as the game's guess number `position`, counting from 1. Fails if the
        game already has a guess at that position, or if position is above max_guesses."""
