# Wordle

A full-stack Wordle game: a React frontend and a FastAPI backend that stores games in SQLite.

It differs from the original Wordle in two ways:

- **Multiple games.** You can start as many games as you like. Each game has its own id.
- **Word length 5 to 8.** You choose the length when you start a game. You get one more guess than the word has letters: 6 guesses for a 5-letter word, 9 for an 8-letter word.

## Game rules

- Each guess must be a word in the game's word list, with the same length as the answer.
- After each guess, every letter is marked:
  - **green** (`correct`): in the answer, in this position.
  - **yellow** (`misplaced`): in the answer, in another position.
  - **gray** (`incorrect`): not in the answer, or already accounted for by other copies of that letter.
- A letter that appears more than once is scored copy by copy. If the answer has one `E` and you guess two, only one is marked green or yellow.
- You win by guessing the answer. You lose when you run out of guesses, and the answer is then shown.

## Running the app

### Requirements

- Docker, for the backend
- Node.js and npm, for the frontend
- Python 3, to create the database (it uses only the standard library)

### 1. Create the database

Run this once, from the repo root:

```bash
python3 backend/setup_db.py
```

This creates `backend/games.db` and loads the 368 words in `backend/word_lists/answers.txt`. That list is mock data: only those words are accepted as guesses.

To use a different word list, pass its path. The file needs one lowercase word per line, 5 to 8 letters, with plurals removed. Every word can be picked as an answer, so leave out obscure or offensive words.

```bash
python3 backend/setup_db.py path/to/word_list.txt
```

The script stops if `backend/games.db` already exists. Delete the file to start over.

### 2. Start the backend

```bash
docker compose up --build
```

The API runs at `http://localhost:8000` and reloads when you edit backend files. Interactive API docs are at `http://localhost:8000/docs`.

Add `-d` to run it in the background. Stop it with:

```bash
docker compose down
```

### 3. Start the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in a browser.

## How it works

### Overview

```
Browser (React, :5173)  --HTTP/JSON-->  FastAPI (:8000)  -->  SQLite (backend/games.db)
```

The frontend holds no game logic. It sends each action to the API and displays the game the API returns. The backend picks the answer, checks and scores guesses, and decides when a game is won or lost. The answer is not sent to the browser until the game is over.

### Frontend

All of the UI is in `frontend/src/App.tsx`:

- You choose a word length and start a game.
- You type guesses with the physical keyboard or the on-screen keyboard.
- The current game's id is kept in the URL (`?game=<id>`), so refreshing the page reopens the same game. An unknown id clears the URL.

`frontend/src/api-types.ts` holds the TypeScript types for the API's responses. A backend test fails if they stop matching the Python types in `backend/services/game_service.py`.

### API

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| `POST` | `/api/v1/games` | `{"length": 5}` (5 to 8) | the new game |
| `GET` | `/api/v1/games/{id}` | | the game |
| `POST` | `/api/v1/games/{id}/guesses` | `{"word": "crane", "guess_number": 1}` | the game after the guess |
| `GET` | `/health` | | `{"status": "healthy"}`, or 503 if the database can't be used |

Every game endpoint returns the whole game:

```json
{
  "id": "3f2a...",
  "length": 5,
  "max_guesses": 6,
  "status": "playing",
  "guesses": [
    { "word": "crane", "feedback": ["incorrect", "correct", "misplaced", "incorrect", "incorrect"] }
  ],
  "answer": null
}
```

`status` is `playing`, `won` or `lost`. `answer` is `null` while the game is being played.

`guess_number` must be the number of the next guess: 1 for the first guess, 2 for the second, and so on. The API rejects a different word sent with a number that's already used, so a request from an out-of-date page can't add a guess by mistake. Sending the same word with the same number again, for example to retry after a lost response, returns the current game without adding a guess.

Errors return a JSON body with a `detail` field that gives the reason:

| Status | When |
| --- | --- |
| 400 | The guess was rejected: not a word, wrong length, wrong `guess_number`, or the game is over. A repeat of a guess already made is not rejected |
| 404 | No game has that id |
| 422 | The request body is malformed, or `length` is outside 5 to 8 |
| 429 | Too many requests from one IP address (60 per minute by default) |
| 500 | An unexpected error on the server. The traceback is in the backend log |
| 503 | The database is busy or unavailable, or the word list has no words of the requested length |

### Backend layout

All paths are under `backend/`.

| Path | What it does |
| --- | --- |
| `main.py` | Entry point. Uvicorn runs `main:app` |
| `app.py` | Builds the app: middleware, error handlers and routes |
| `controllers/routes.py` | The HTTP endpoints. They check the request body and call the game service |
| `services/game_service.py` | The game logic: creating games, checking and scoring guesses, working out the status |
| `data/database.py` | The interface the game service uses to read and write data |
| `data/sqlite_database.py` | The SQLite implementation of that interface |
| `data/schema.sql` | Tables: `games`, `guesses` and `words` |
| `errors/` | One file per error. Each holds the exception and the handler that turns it into an HTTP response |
| `middleware/` | Rate limiting, request logging, error logging, and turning uncaught exceptions into a JSON 500 |
| `logger/` | Where log lines go. The default writes to uvicorn's log |
| `setup_db.py` | Creates the database and loads a word list |

A guess goes through these steps:

1. The route in `controllers/routes.py` receives the request and validates its body.
2. `submit_guess` in `services/game_service.py` opens a database transaction, loads the game, and checks the guess. If it is invalid, it raises `InvalidGuess` (or `GameNotFound` for an unknown id).
3. If the guess is valid, it is saved, and the game is read back with each guess scored and the status worked out.
4. The handler in `errors/` turns a raised error into a 400, 404 or 503 response.

Games store only the answer, the number of guesses allowed, and the words guessed. Scores and status are worked out each time a game is read.

The SQLite connection is shared, and only one transaction runs at a time. A request that waits longer than 5 seconds for its turn gets a 503. To use a different database, write another class that implements `data/database.py` and change the import at the top of `services/game_service.py`.

### Settings

The backend reads these environment variables. All but `DATABASE_PATH` are set in `docker-compose.yml`:

| Variable | Default | Meaning |
| --- | --- | --- |
| `CORS_ORIGINS` | `http://localhost:5173` | Origins whose pages may call the API, separated by commas. Each is a scheme, host and optional port, with no trailing slash |
| `RATE_LIMIT` | `60` | Requests allowed per minute for each IP address |
| `DB_LOCK_TIMEOUT` | `5` | Seconds a request waits for its turn at the database |
| `DB_CONNECT_TIMEOUT` | `5` | Seconds SQLite waits when another connection has the database locked |
| `DATABASE_PATH` | `backend/games.db` | Path to the database file |

The frontend reads one variable:

| Variable | Default | Meaning |
| --- | --- | --- |
| `VITE_API_URL` | `http://localhost:8000` | Where the backend is served, with no trailing slash. The frontend adds `/api/v1` |

Vite builds `VITE_API_URL` into the JavaScript bundle. It is read when `npm run dev` starts or when `npm run build` runs, not when the built files are served. Set it in `frontend/.env.local`, which git ignores, or on the command line.

### Deploying to another host

The frontend and backend must agree on each other's address. For example, with the frontend at `https://wordle.example.com` and the backend at `https://api.example.com`:

1. Set `CORS_ORIGINS=https://wordle.example.com` in the backend's environment.
2. Build the frontend with the backend's address:

   ```bash
   cd frontend && VITE_API_URL=https://api.example.com npm run build
   ```

3. Serve the files in `frontend/dist/` from any static file host.

If the two don't match, the browser blocks the frontend's requests and the console shows a CORS error.

## Tests and checks

Run these from the repo root. Each `make` command is a short name for a longer command in the `Makefile`. On Windows, where `make` is not installed by default, run those commands directly.

| Command | What it does |
| --- | --- |
| `make test` | Backend unit tests (pytest), in Docker |
| `make lint` | Backend lint (Ruff) and type check (mypy, strict mode), in Docker |
| `make check` | `make lint`, then `make test` |
| `make e2e` | End-to-end tests in a real browser |

Ruff requires a type on every function argument and return value. Both tools are configured in `backend/pyproject.toml`.

### End-to-end tests

These start both servers and drive the frontend in Chromium. The backend runs with your local Python, not Docker, and uses its own test database (`backend/e2e.db`). Stop any servers on ports 8000 and 5173 before running them.

Install the dependencies once, from the repo root:

```bash
pip install -r backend/requirements.txt
```

```bash
cd frontend && npm install && npx playwright install chromium
```

Then run, from the repo root:

```bash
make e2e
```

The tests are in `frontend/e2e/`, one scenario per file. `frontend/e2e/fixtures/seed_db.py` creates the test database with a small word list and games with known answers, which the tests open by id.
