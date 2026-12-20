CREATE TABLE games (
    id TEXT NOT NULL PRIMARY KEY,
    answer TEXT NOT NULL,
    max_guesses INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE guesses (
    id INTEGER PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES games (id),
    word TEXT NOT NULL
);

CREATE INDEX guesses_game_id ON guesses (game_id);

CREATE TABLE words (
    word TEXT NOT NULL,
    length INTEGER NOT NULL GENERATED ALWAYS AS (length(word)) STORED
);

CREATE UNIQUE INDEX words_length_word ON words (length, word);
