"""Create backend/games.db and fill the words table.

NOTE: by default this loads word_lists/answers.txt, a short hand-picked list of
368 common words. It is mock data for local development and testing only: with
it, only those words are accepted as guesses.

For real use, load an exhaustive word list instead, by passing its path:

    python3 backend/setup_db.py path/to/word_list.txt

The file should hold one lowercase word per line, 5-8 letters, with plurals
already removed. Every word in the table can be both a guess and an answer, so
also leave out words that would make poor answers (obscure or offensive ones).
word_lists/words.txt is not suitable as it is, because it still has plurals.
"""

import os
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).parent
DATABASE = Path(os.environ.get("DATABASE_PATH", HERE / "games.db"))
SCHEMA = HERE / "data" / "schema.sql"
MOCK_WORDS = HERE / "word_lists" / "answers.txt"


def main() -> None:
    word_list = Path(sys.argv[1]) if len(sys.argv) > 1 else MOCK_WORDS
    if DATABASE.exists():
        sys.exit(f"{DATABASE} already exists. Delete it first to start over.")

    words = word_list.read_text().split()
    with sqlite3.connect(DATABASE) as db:
        db.executescript(SCHEMA.read_text())
        db.executemany("INSERT INTO words (word) VALUES (?)", [(word,) for word in words])
    print(f"Created {DATABASE} with {len(words)} words from {word_list}")


if __name__ == "__main__":
    main()
