import os
import sqlite3
from pathlib import Path

# backend/games.db, unless DATABASE_PATH says otherwise (the end-to-end tests use their own)
PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).parent.parent / "games.db"))

# Seconds to wait when another connection has the database locked, before giving up
# (sqlite3.connect's timeout). Defaults to 5.
CONNECT_TIMEOUT = float(os.environ.get("DB_CONNECT_TIMEOUT", "5"))

_connection: sqlite3.Connection | None = None


def get_dbc() -> sqlite3.Connection:
    """Return the app's single SQLite connection, opening it on the first call.

    The database must already exist (see setup_db.py): a missing file raises an error
    rather than being created empty. The connection is shared between
    threads, so only call this while holding the lock in SqliteDatabase.transaction().
    """
    global _connection
    if _connection is None:
        # mode=rw opens an existing file only
        _connection = sqlite3.connect(
            f"file:{PATH}?mode=rw", uri=True, timeout=CONNECT_TIMEOUT, check_same_thread=False
        )
        _connection.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys by default
    return _connection
