import random
from contextlib import contextmanager

from data.database import Database, StoredGame

WORDS = """
crane plant speed abide eagle geese apple paper
planet orange
kitchen blanket
mushroom keyboard
""".split()


class FakeDatabase(Database):
    """Keeps everything in memory, so tests never touch games.db."""

    def __init__(self):
        self.games = {}
        self.guesses = {}
        self.ready = True
        self.words = list(WORDS)

    # The tests swap in an instance of this fake for the Database class, so this is an
    # instance method where the interface has a class method
    @contextmanager
    def transaction(self):  # type: ignore[override]
        yield self

    def is_ready(self):
        return self.ready

    def get_random_word(self, length):
        matching = [word for word in self.words if len(word) == length]
        return random.choice(matching) if matching else None

    def is_word(self, word):
        return word in self.words

    def create_game(self, game_id, answer, max_guesses):
        self.games[game_id] = StoredGame(answer, max_guesses)
        self.guesses[game_id] = []

    def get_game(self, game_id):
        return self.games.get(game_id)

    def get_guesses(self, game_id):
        return list(self.guesses[game_id])

    def add_guess(self, game_id, position, word):
        # Mirrors the real table's constraints, so a test can't save a guess the database would refuse
        assert position == len(self.guesses[game_id]) + 1
        assert position <= self.games[game_id].max_guesses
        self.guesses[game_id].append(word)
