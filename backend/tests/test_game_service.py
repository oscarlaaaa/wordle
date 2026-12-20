import pytest

from errors.game_not_found import GameNotFound
from errors.invalid_guess import InvalidGuess
from errors.no_words_available import NoWordsAvailable
from services.game_service import create_game, get_game, is_database_ready, submit_guess



def play(game_id, word):
    """Submit a guess with the correct guess number."""
    return submit_guess(game_id, word, len(get_game(game_id)["guesses"]) + 1)


LETTERS = {"c": "correct", "m": "misplaced", "i": "incorrect"}

# (answer, wrong guess) for every word length
EVERY_LENGTH = [
    ("crane", "plant"),
    ("planet", "orange"),
    ("kitchen", "blanket"),
    ("mushroom", "keyboard"),
]


# Database health


def test_database_is_ready(db):
    assert is_database_ready()


def test_database_is_not_ready(db):
    db.ready = False

    assert not is_database_ready()


def test_database_that_fails_to_open_is_not_ready(db, monkeypatch):
    def fail():
        raise OSError("unable to open database file")

    monkeypatch.setattr(db, "transaction", fail)

    assert not is_database_ready()


# Creating games


@pytest.mark.parametrize("length", [5, 6, 7, 8])
def test_new_game_is_empty_and_in_progress(db, length):
    game = create_game(length)

    assert game["length"] == length
    assert game["status"] == "playing"
    assert game["guesses"] == []
    assert game["max_guesses"] == length + 1
    assert len(db.get_game(game["id"]).answer) == length


def test_answer_is_hidden_while_playing(make_game):
    game_id = make_game(answer="crane", guesses=["plant"])

    assert get_game(game_id)["answer"] is None


@pytest.mark.parametrize("finished_game", ["won_game", "lost_game"])
def test_answer_is_shown_once_the_game_is_over(request, finished_game):
    game_id = request.getfixturevalue(finished_game)

    assert get_game(game_id)["answer"] == "crane"


def test_games_are_independent(make_game):
    first, second = make_game(), make_game()

    play(first, "plant")

    assert len(get_game(first)["guesses"]) == 1
    assert get_game(second)["guesses"] == []


def test_new_games_get_different_ids(db):
    assert create_game(5)["id"] != create_game(5)["id"]


def test_no_words_of_the_length_creates_no_game(db):
    db.words = [word for word in db.words if len(word) != 6]

    with pytest.raises(NoWordsAvailable, match="No 6-letter words are available"):
        create_game(6)

    assert db.games == {}


# Winning and losing


def test_correct_guess_wins(make_game):
    game = play(make_game(answer="crane"), "crane")

    assert game["status"] == "won"
    assert game["guesses"][0]["feedback"] == ["correct"] * 5


@pytest.mark.parametrize("answer, wrong", EVERY_LENGTH)
def test_player_gets_one_more_turn_than_letters(make_game, answer, wrong):
    game_id = make_game(answer)

    for _ in range(len(answer)):
        assert play(game_id, wrong)["status"] == "playing"

    assert play(game_id, wrong)["status"] == "lost"


@pytest.mark.parametrize("max_guesses", [1, 3, 10])
def test_game_is_lost_after_its_own_number_of_guesses(make_game, max_guesses):
    game_id = make_game(answer="crane", max_guesses=max_guesses)

    for _ in range(max_guesses - 1):
        assert play(game_id, "plant")["status"] == "playing"

    assert play(game_id, "plant")["status"] == "lost"


def test_can_win_on_the_last_of_its_own_guesses(make_game):
    game_id = make_game(answer="crane", guesses=["plant"] * 2, max_guesses=3)

    assert play(game_id, "crane")["status"] == "won"


@pytest.mark.parametrize("answer, wrong", EVERY_LENGTH)
def test_can_win_on_the_last_turn(make_game, answer, wrong):
    game_id = make_game(answer, guesses=[wrong] * len(answer))

    assert play(game_id, answer)["status"] == "won"


@pytest.mark.parametrize("finished_game", ["won_game", "lost_game"])
def test_finished_game_rejects_guesses(db, request, finished_game):
    game_id = request.getfixturevalue(finished_game)
    before = db.get_guesses(game_id)

    with pytest.raises(InvalidGuess, match="Game is over"):
        play(game_id, "crane")

    assert db.get_guesses(game_id) == before


# Checking guesses


@pytest.mark.parametrize(
    "word, message",
    [
        ("", "Guess must be 5 letters"),
        ("cat", "Guess must be 5 letters"),
        ("planet", "Guess must be 5 letters"),
        ("zzzzz", "Not a valid word"),
    ],
)
def test_invalid_guess_is_rejected_without_using_a_turn(make_game, word, message):
    game_id = make_game(answer="crane")

    with pytest.raises(InvalidGuess, match=message):
        play(game_id, word)

    assert get_game(game_id)["guesses"] == []


def test_guess_can_be_uppercase(make_game):
    game = play(make_game(answer="crane"), "CRANE")

    assert game["status"] == "won"
    assert game["guesses"][0]["word"] == "crane"


def test_guesses_are_returned_in_order(make_game):
    game_id = make_game(answer="crane")

    for word in ["speed", "apple", "plant"]:
        play(game_id, word)

    assert [guess["word"] for guess in get_game(game_id)["guesses"]] == ["speed", "apple", "plant"]


def test_unknown_game(db):
    with pytest.raises(GameNotFound):
        get_game("missing")
    with pytest.raises(GameNotFound):
        play("missing", "crane")


# Guess numbers


@pytest.mark.parametrize("number", [0, 1, 3, -1])
def test_wrong_guess_number_is_rejected_without_using_a_turn(make_game, number):
    game_id = make_game(answer="crane", guesses=["plant"])

    with pytest.raises(InvalidGuess, match="Expected guess number 2"):
        submit_guess(game_id, "speed", number)

    assert len(get_game(game_id)["guesses"]) == 1


def test_repeated_request_only_counts_once_and_returns_the_game(make_game):
    game_id = make_game(answer="crane")

    first = submit_guess(game_id, "plant", 1)
    repeated = submit_guess(game_id, "PLANT", 1)

    assert repeated == first
    assert len(get_game(game_id)["guesses"]) == 1


def test_repeated_earlier_guess_returns_the_current_game(make_game):
    game_id = make_game(answer="crane", guesses=["plant", "speed"])

    assert submit_guess(game_id, "plant", 1) == get_game(game_id)


@pytest.mark.parametrize("finished_game", ["won_game", "lost_game"])
def test_repeated_last_guess_of_a_finished_game_returns_the_game(request, finished_game):
    game_id = request.getfixturevalue(finished_game)
    game = get_game(game_id)

    assert submit_guess(game_id, game["guesses"][-1]["word"], len(game["guesses"])) == game


def test_different_word_for_a_turn_already_taken_is_rejected(make_game):
    game_id = make_game(answer="crane", guesses=["plant"])

    with pytest.raises(InvalidGuess, match="Expected guess number 2"):
        submit_guess(game_id, "speed", 1)

    assert len(get_game(game_id)["guesses"]) == 1


def test_finished_game_says_game_over_even_with_a_wrong_number(won_game):
    with pytest.raises(InvalidGuess, match="Game is over"):
        submit_guess(won_game, "crane", 99)


# Feedback: c = correct, m = misplaced, i = incorrect


@pytest.mark.parametrize(
    "answer, guess, expected",
    [
        ("crane", "crane", "ccccc"),
        ("crane", "plant", "iicci"),
        ("abide", "speed", "iimim"),  # the answer has one E, so only the first E counts
        ("eagle", "geese", "mmiic"),  # the exact match at the end uses up one of two E's
        ("apple", "paper", "mmcmi"),  # both P's count because the answer has two
        ("mushroom", "keyboard", "iiiimimi"),
    ],
)
def test_feedback(make_game, answer, guess, expected):
    game = play(make_game(answer), guess)

    assert game["guesses"][0]["feedback"] == [LETTERS[letter] for letter in expected]
