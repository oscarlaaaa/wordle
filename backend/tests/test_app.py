"""Tests through HTTP, against the whole app from create_app(): routes, request
validation, middleware and the mapping from errors to status codes. The database
is the in-memory fake (see conftest.py)."""

import pytest
from fastapi.testclient import TestClient

from app import create_app
from errors.database_busy import DatabaseBusy
from services import game_service

FRONTEND = {"Origin": "http://localhost:5173"}


@pytest.fixture
def make_client(db, monkeypatch):
    """Build the app with the given settings, read from the environment as in production."""

    def make(rate_limit=1000, cors_origins="http://localhost:5173"):
        monkeypatch.setenv("RATE_LIMIT", str(rate_limit))
        monkeypatch.setenv("CORS_ORIGINS", cors_origins)
        return TestClient(create_app())

    return make


@pytest.fixture
def client(make_client):
    return make_client()


def guess(client, game_id, word, guess_number=1):
    return client.post(f"/api/v1/games/{game_id}/guesses", json={"word": word, "guess_number": guess_number})


# Games


def test_new_game_is_returned_without_its_answer(client):
    response = client.post("/api/v1/games", json={"length": 6})

    assert response.status_code == 200
    game = response.json()
    assert game["length"] == 6
    assert game["max_guesses"] == 7
    assert game["status"] == "playing"
    assert game["guesses"] == []
    assert game["answer"] is None


@pytest.mark.parametrize("body", [{"length": 4}, {"length": 9}, {"length": "five"}, {}])
def test_bad_new_game_body_is_422(client, body):
    assert client.post("/api/v1/games", json=body).status_code == 422


def test_game_can_be_read_back(client, make_game):
    game_id = make_game(answer="crane", guesses=["plant"])

    response = client.get(f"/api/v1/games/{game_id}")

    assert response.status_code == 200
    assert [g["word"] for g in response.json()["guesses"]] == ["plant"]


def test_unknown_game_is_404(client):
    response = client.get("/api/v1/games/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Game not found"}


# Guesses


def test_guess_is_scored(client, make_game):
    response = guess(client, make_game(answer="crane"), "plant")

    assert response.status_code == 200
    assert response.json()["guesses"] == [
        {"word": "plant", "feedback": ["incorrect", "incorrect", "correct", "correct", "incorrect"]}
    ]


def test_winning_guess_reveals_the_answer(client, make_game):
    game = guess(client, make_game(answer="crane"), "crane").json()

    assert game["status"] == "won"
    assert game["answer"] == "crane"


@pytest.mark.parametrize(
    "word, guess_number, message",
    [
        ("zzzzz", 1, "Not a valid word"),
        ("cat", 1, "Guess must be 5 letters"),
        ("plant", 2, "Expected guess number 1"),
    ],
)
def test_rejected_guess_is_400(client, make_game, word, guess_number, message):
    response = guess(client, make_game(answer="crane"), word, guess_number)

    assert response.status_code == 400
    assert response.json() == {"detail": message}


def test_repeated_guess_returns_the_game_instead_of_an_error(client, make_game):
    game_id = make_game(answer="crane")
    first = guess(client, game_id, "plant", 1)

    repeated = guess(client, game_id, "plant", 1)

    assert repeated.status_code == 200
    assert repeated.json() == first.json()


def test_guess_on_a_finished_game_is_400(client, won_game):
    response = guess(client, won_game, "crane", 3)

    assert response.status_code == 400
    assert response.json() == {"detail": "Game is over"}


def test_guess_on_an_unknown_game_is_404(client):
    assert guess(client, "missing", "crane").status_code == 404


@pytest.mark.parametrize("body", [{"word": "crane"}, {"guess_number": 1}, {"word": "crane", "guess_number": "one"}])
def test_bad_guess_body_is_422(client, make_game, body):
    assert client.post(f"/api/v1/games/{make_game()}/guesses", json=body).status_code == 422


# Server-side failures


def test_busy_database_is_503(client, db, monkeypatch):
    def busy():
        raise DatabaseBusy("Database is busy, try again shortly")

    monkeypatch.setattr(db, "transaction", busy)

    response = client.post("/api/v1/games", json={"length": 5})

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is busy, try again shortly"}


def test_no_words_of_the_length_is_503(client, db):
    db.words = []

    response = client.post("/api/v1/games", json={"length": 5})

    assert response.status_code == 503
    assert response.json() == {"detail": "No 5-letter words are available"}


def test_uncaught_exception_is_a_json_500_the_frontend_can_read(client, monkeypatch):
    def crash(length):
        raise RuntimeError("boom")

    monkeypatch.setattr(game_service, "create_game", crash)

    response = client.post("/api/v1/games", json={"length": 5}, headers=FRONTEND)

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert response.headers["access-control-allow-origin"] == FRONTEND["Origin"]


# Health


def test_health_is_200_when_the_database_is_ready(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_health_is_503_when_the_database_is_not_ready(client, db):
    db.ready = False

    assert client.get("/health").status_code == 503


# CORS


def test_error_responses_have_cors_headers(client):
    response = client.get("/api/v1/games/missing", headers=FRONTEND)

    assert response.headers["access-control-allow-origin"] == FRONTEND["Origin"]


def preflight(client, origin):
    return client.options("/api/v1/games", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})


def test_other_origins_are_refused(client):
    response = preflight(client, "https://evil.example.com")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_allowed_origins_come_from_cors_origins(make_client):
    client = make_client(cors_origins="https://wordle.example.com, https://other.example.com")

    assert preflight(client, "https://wordle.example.com").status_code == 200
    assert preflight(client, "https://other.example.com").status_code == 200
    assert preflight(client, "http://localhost:5173").status_code == 400


# Rate limiting and timing


def test_too_many_requests_is_429_and_readable_by_the_frontend(make_client):
    client = make_client(rate_limit=2)

    statuses = [client.get("/health", headers=FRONTEND).status_code for _ in range(3)]
    response = client.get("/health", headers=FRONTEND)

    assert statuses == [200, 200, 429]
    assert response.status_code == 429
    assert "retry-after" in response.headers
    assert response.headers["access-control-allow-origin"] == FRONTEND["Origin"]


def test_responses_say_how_long_they_took(client):
    assert client.get("/health").headers["server-timing"].startswith("app;dur=")
