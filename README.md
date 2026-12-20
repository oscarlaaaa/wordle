# Wordle Full Stack Assessment

## Background

Wordle is a simple game in which you have to guess a five-letter word. You get six guesses, learning a little more information with each guess, and eventually narrow your guesses down to find the answer.

You can play an online version of Wordle [here](https://www.nytimes.com/games/wordle/index.html).

## Rules

1. Letters that are in the answer and in the right place turn green.
2. Letters that are in the answer but in the wrong place turn yellow.
3. Letters that are not in the answer turn gray.
4. Answers are never plural.
5. Letters can appear more than once. So if your guess includes two of one letter, they may both turn yellow, both turn green, or one could be yellow and the other green.
6. Each guess must be a valid word in Wordle's dictionary. You can't guess ABCDE, for instance.
7. You do not have to include correct letters in subsequent guesses.
8. You have six guesses to solve the Wordle.

## Goal

Your goal is to design and build a full stack Wordle application with both a REST API backend and a React frontend.

In our version of Wordle, there are 2 key differences from the original:

1. **Multiple Games**: The user can create and play as many games as they want.
2. **Configurable Word Length**: The user can configure the number of letters in the target word to be anywhere between 5 to 8 letters, but they will always only have N+1 turns to guess the word. For instance, traditional Wordle involves guessing a five-letter word over six turns, but in our version, the user can pick 7 as the number of letters and get 8 turns to guess the word.

### Backend Requirements

- Build a REST API that supports:
  - Creating a new game (with configurable word length 5-8)
  - Submitting guesses and receiving feedback (green/yellow/gray for each letter)
  - Retrieving game state
  - Validating that guesses are real words
- Use appropriate data storage for game state

### Frontend Requirements

- Build a React UI that allows users to:
  - Start a new game with a selected word length (5-8 letters)
  - Enter guesses via an on-screen keyboard or physical keyboard
  - See feedback for each guess (green/yellow/gray letters)
  - View their guess history for the current game
  - See when they've won or lost

**Use of AI is allowed and encouraged for this assessment.**

---

## Getting Started

This repository includes boilerplate code to help you get started quickly.

### Project Structure

```
wordle-starter/
├── frontend/           # React application (Vite)
├── backend/            # FastAPI application
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

### Frontend

The frontend is a React application built with Vite. It is pre-configured with CORS support to communicate with the backend.

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173`.

**Key files to modify:**
- `frontend/src/App.tsx` - Main application component, start building your UI here
- `frontend/src/App.css` - Application styles
- Add new components in `frontend/src/components/` as needed

### Backend

Create the database once, before the first run:

```bash
python3 backend/setup_db.py
```

**This fills the database with mock data:** 368 common words from `backend/word_lists/answers.txt`, so only those words are accepted as guesses. For real use, pass an exhaustive list of 5–8 letter words with plurals removed, one per line: `python3 backend/setup_db.py path/to/word_list.txt`. See `backend/setup_db.py` for details.

The backend is a FastAPI application with CORS already configured for the frontend. Run it using Docker Compose:

```bash
docker compose up --build
```

This will build and start the backend container with hot-reloading enabled. The API will be available at `http://localhost:8000/api/v1`.

To run in detached mode (background):

```bash
docker compose up -d --build
```

To stop the container:

```bash
docker compose down
```

To run the tests:

```bash
make test
```

To lint and type-check the backend:

```bash
make lint
```

Ruff requires a type on every function argument and return value, and mypy (in strict mode) checks the types and flags values that quietly become untyped. Both are set up in `backend/pyproject.toml`.

`make check` runs the lint and the unit tests together. Each `make` command is a short name for a longer one, listed in the `Makefile`. On Windows, `make` isn't installed by default, so you can run those commands directly instead.

API documentation is automatically available at `http://localhost:8000/docs`.

### End-to-end tests

These drive a real browser through the frontend against a real backend. They start both servers themselves, with the backend using its own seeded database (`backend/e2e.db`), so stop any dev servers on ports 8000 and 5173 first.

The backend runs with your local Python here, not Docker, so install its packages once. From the repo root:

```bash
pip install -r backend/requirements.txt
cd frontend
npm install
npx playwright install chromium
```

Then, from the repo root:

```bash
make e2e
```

The tests are in `frontend/e2e/`, one per file. Their shared helpers and test data are in `frontend/e2e/fixtures/`, where `seed_db.py` creates the test database with a small word list and games with known answers, which the tests open by their ids.

**Key files to modify:**
- `backend/main.py` - Add your API endpoints here
- `backend/requirements.txt` - Add any additional Python dependencies

### Development Workflow

1. Start the backend with `docker compose up --build`
2. Start the frontend with `cd frontend && npm install && npm run dev`
3. Build your API endpoints in `backend/main.py`
4. Build your UI in the `frontend/src/` directory
5. The frontend is configured to make requests to `http://localhost:8000/api/v1`

