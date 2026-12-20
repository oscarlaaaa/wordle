import sqlite3
from pathlib import Path

import pytest

from data import sqlite_connection, sqlite_database
from data.sqlite_database import SqliteDatabase
from errors.database_busy import DatabaseBusy

SCHEMA = Path(__file__).parents[1] / "data" / "schema.sql"


@pytest.fixture
def database(tmp_path, monkeypatch):
    """A real SQLite database in a temporary folder, with short timeouts."""
    path = tmp_path / "games.db"
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA.read_text())
    monkeypatch.setattr(sqlite_connection, "PATH", path)
    monkeypatch.setattr(sqlite_connection, "CONNECT_TIMEOUT", 0.1)
    monkeypatch.setattr(sqlite_connection, "_connection", None)
    monkeypatch.setattr(sqlite_database, "LOCK_TIMEOUT", 0.1)
    yield path
    if sqlite_connection._connection:
        sqlite_connection._connection.close()


def test_transaction_saves_data(database):
    with SqliteDatabase.transaction() as db:
        db.create_game("game-1", "crane", 6)

    with SqliteDatabase.transaction() as db:
        assert db.get_game("game-1") == ("crane", 6)


def test_waiting_too_long_for_the_lock_is_busy(database):
    sqlite_database.lock.acquire()  # as if another request were stuck in a transaction
    try:
        with pytest.raises(DatabaseBusy):
            with SqliteDatabase.transaction():
                pass
    finally:
        sqlite_database.lock.release()


def test_database_locked_by_another_connection_is_busy(database):
    other = sqlite3.connect(database)
    other.execute("BEGIN IMMEDIATE")  # holds the write lock
    try:
        with pytest.raises(DatabaseBusy):
            with SqliteDatabase.transaction():
                pass
    finally:
        other.rollback()
        other.close()


def test_lock_is_released_after_busy_and_after_errors(database):
    with pytest.raises(ValueError):
        with SqliteDatabase.transaction():
            raise ValueError

    with SqliteDatabase.transaction():
        pass
    assert not sqlite_database.lock.locked()


def test_random_word_of_a_missing_length_is_none(database):
    with sqlite3.connect(database) as other:
        other.execute("INSERT INTO words (word) VALUES ('crane')")

    with SqliteDatabase.transaction() as db:
        assert db.get_random_word(5) == "crane"
        assert db.get_random_word(6) is None


# Constraints on guesses


@pytest.fixture
def game(database):
    with SqliteDatabase.transaction() as db:
        db.create_game("game-1", "crane", 2)
    return "game-1"


def test_guesses_are_returned_in_order_of_position(game):
    with SqliteDatabase.transaction() as db:
        db.add_guess(game, 2, "plant")
        db.add_guess(game, 1, "speed")

        assert db.get_guesses(game) == ["speed", "plant"]


def test_two_guesses_at_one_position_are_refused(game):
    with SqliteDatabase.transaction() as db:
        db.add_guess(game, 1, "plant")

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        with SqliteDatabase.transaction() as db:
            db.add_guess(game, 1, "speed")


@pytest.mark.parametrize("position", [0, 3])
def test_guess_outside_the_games_guesses_is_refused(game, position):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        with SqliteDatabase.transaction() as db:
            db.add_guess(game, position, "plant")


def test_guess_with_a_different_max_guesses_than_its_game_is_refused(game):
    # As if a guess were inserted with a wrong copy of max_guesses, to get past the CHECK
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        with SqliteDatabase.transaction():
            sqlite_connection.get_dbc().execute(
                "INSERT INTO guesses (game_id, max_guesses, position, word) VALUES (?, 10, 3, 'plant')", (game,)
            )
