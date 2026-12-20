import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock

from data.database import Database, StoredGame
from data.sqlite_connection import get_dbc
from errors.database_busy import DatabaseBusy

# FastAPI runs endpoints on several threads that share one connection,
# so only one transaction may run at a time.
lock = Lock()

# Seconds a request waits for that lock before giving up. Defaults to 5.
LOCK_TIMEOUT = float(os.environ.get("DB_LOCK_TIMEOUT", "5"))


class SqliteDatabase(Database):
    @classmethod
    @contextmanager
    def transaction(cls) -> Iterator["SqliteDatabase"]:
        if not lock.acquire(timeout=LOCK_TIMEOUT):
            raise DatabaseBusy("Database is busy, try again shortly")
        try:
            with get_dbc() as connection:  # commits on success, rolls back on error
                # IMMEDIATE takes the write lock before anything is read
                connection.execute("BEGIN IMMEDIATE")
                yield cls()
        except sqlite3.OperationalError as error:
            # Another connection held the database for longer than CONNECT_TIMEOUT
            if "locked" in str(error):
                raise DatabaseBusy("Database is busy, try again shortly") from error
            raise
        finally:
            lock.release()

    def is_ready(self) -> bool:
        try:
            get_dbc().execute("SELECT 1 FROM games LIMIT 1")  # fails if the table is missing
            return get_dbc().execute("SELECT 1 FROM words LIMIT 1").fetchone() is not None
        except sqlite3.Error:
            return False

    def get_random_word(self, length: int) -> str | None:
        row = get_dbc().execute(
            "SELECT word FROM words WHERE length = ? ORDER BY RANDOM() LIMIT 1", (length,)
        ).fetchone()
        return str(row[0]) if row else None

    def is_word(self, word: str) -> bool:
        # length is included because the index is on (length, word)
        row = get_dbc().execute(
            "SELECT 1 FROM words WHERE length = ? AND word = ?", (len(word), word)
        ).fetchone()
        return row is not None

    def create_game(self, game_id: str, answer: str, max_guesses: int) -> None:
        get_dbc().execute(
            "INSERT INTO games (id, answer, max_guesses) VALUES (?, ?, ?)", (game_id, answer, max_guesses)
        )

    def get_game(self, game_id: str) -> StoredGame | None:
        row = get_dbc().execute("SELECT answer, max_guesses FROM games WHERE id = ?", (game_id,)).fetchone()
        return StoredGame(*row) if row else None

    def get_guesses(self, game_id: str) -> list[str]:
        rows = get_dbc().execute("SELECT word FROM guesses WHERE game_id = ? ORDER BY position", (game_id,))
        return [word for (word,) in rows]

    def add_guess(self, game_id: str, position: int, word: str) -> None:
        # max_guesses is copied from the game so the table's CHECK constraint can read it
        get_dbc().execute(
            "INSERT INTO guesses (game_id, max_guesses, position, word) "
            "SELECT id, max_guesses, ?, ? FROM games WHERE id = ?",
            (position, word, game_id),
        )
