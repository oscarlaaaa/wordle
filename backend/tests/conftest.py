import pytest

from services import game_service
from tests.fixtures.fake_database import FakeDatabase


@pytest.fixture
def db(monkeypatch):
    """Swap the real database for an empty fake one."""
    fake = FakeDatabase()
    monkeypatch.setattr(game_service, "Database", fake)
    return fake


@pytest.fixture
def make_game(db):
    """Create a game with a known answer and, optionally, guesses already made."""

    def make(answer="crane", guesses=(), max_guesses=None):
        game_id = f"game-{len(db.games) + 1}"
        db.create_game(game_id, answer, max_guesses or len(answer) + 1)
        for position, word in enumerate(guesses, start=1):
            db.add_guess(game_id, position, word)
        return game_id

    return make


@pytest.fixture
def won_game(make_game):
    return make_game(answer="crane", guesses=["plant", "crane"])


@pytest.fixture
def lost_game(make_game):
    return make_game(answer="crane", guesses=["plant"] * 6)
