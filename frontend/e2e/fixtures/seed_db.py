"""Create a fresh database for the end-to-end tests, at DATABASE_PATH.

It holds a small word list, plus games with known answers that tests open by id
(through ?game=<id>), so they know the answer without any test code in the app.
"""

import os
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
SCHEMA = HERE.parents[2] / "backend" / "data" / "schema.sql"
DATABASE = Path(os.environ["DATABASE_PATH"])

# id -> answer. Each test uses its own game. Keep in sync with the tests that use them.
GAMES = {
    "e2e-win": "crane",
    "e2e-lose": "crane",
    "e2e-invalid": "crane",
    "e2e-refresh": "crane",
}

DATABASE.unlink(missing_ok=True)
with sqlite3.connect(DATABASE) as db:
    db.executescript(SCHEMA.read_text())
    db.executemany("INSERT INTO words (word) VALUES (?)", [(w,) for w in (HERE / "words.txt").read_text().split()])
    db.executemany(
        "INSERT INTO games (id, answer, max_guesses) VALUES (?, ?, ?)",
        [(game_id, answer, len(answer) + 1) for game_id, answer in GAMES.items()],
    )
print(f"Seeded {DATABASE} for the end-to-end tests")
