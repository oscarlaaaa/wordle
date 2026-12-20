CREATE TABLE games (
    id TEXT NOT NULL PRIMARY KEY,
    answer TEXT NOT NULL,
    max_guesses INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Lets guesses reference (id, max_guesses) together, below
    UNIQUE (id, max_guesses)
);

CREATE TABLE guesses (
    id INTEGER PRIMARY KEY,
    game_id TEXT NOT NULL,
    -- A copy of the game's max_guesses, because a CHECK can only read its own row.
    -- The foreign key keeps the copy equal to the game's value.
    max_guesses INTEGER NOT NULL,
    position INTEGER NOT NULL, -- 1 for the game's first guess, and so on
    word TEXT NOT NULL,
    FOREIGN KEY (game_id, max_guesses) REFERENCES games (id, max_guesses),
    UNIQUE (game_id, position), -- also serves lookups by game_id
    CHECK (position BETWEEN 1 AND max_guesses)
);

CREATE TABLE words (
    word TEXT NOT NULL,
    length INTEGER NOT NULL GENERATED ALWAYS AS (length(word)) STORED
);

CREATE UNIQUE INDEX words_length_word ON words (length, word);
