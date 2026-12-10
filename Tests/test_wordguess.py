"""
Unit tests for the WordGuess classes: Player, WordList, Board and Game.

Each class is tested on its own. Game tests use a small fixed WordList and a fixed
answer so results never depend on randomness.

Run from the project root with either:
    python -m unittest discover -s Tests -v
    python -m pytest Tests -v
Coverage:
    coverage run --branch -m unittest discover -s Tests
    coverage report -m --fail-under=75
"""

import os
import random
import sys
import unittest

# Make the wordguess package (one folder up) importable no matter where tests are run from.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from wordguess import (  # noqa: E402
    ABSENT,
    CORRECT,
    PRESENT,
    Board,
    Game,
    GameOverError,
    InvalidGuessError,
    Player,
    WordList,
)

C, P, A = CORRECT, PRESENT, ABSENT
SMALL_WORDS = ["crane", "react", "pilot", "sheet", "there", "level", "eager", "speed", "abide", "zebra"]


def make_board(*guesses, answer="crane"):
    """Helper: build a Board that already holds the given guesses scored against `answer`."""
    board = Board()
    for g in guesses:
        board.add_guess(g, answer)
    return board


# =============================================================================
# UNIT TESTS: Player
# =============================================================================
class TestPlayer(unittest.TestCase):
    """Statement coverage of every Player method, plus edge cases for stats."""

    def test_init_defaults(self):
        """Statement coverage: default constructor values."""
        p = Player()
        self.assertEqual(p.name, "")
        self.assertEqual((p.wins, p.games_played, p.current_streak, p.max_streak), (0, 0, 0, 0))
        self.assertEqual(p.guess_distribution, {})

    def test_init_with_name(self):
        self.assertEqual(Player("Alice").name, "Alice")

    def test_str_returns_name(self):
        """Statement coverage: __str__."""
        self.assertEqual(str(Player("Bob")), "Bob")

    def test_won_game_updates_stats_and_returns_name(self):
        """Statement coverage: won_game increments wins, games played, streak and distribution."""
        p = Player("Alice")
        self.assertEqual(p.won_game(3), "Alice")
        self.assertEqual((p.wins, p.games_played, p.current_streak), (1, 1, 1))
        self.assertEqual(p.guess_distribution, {3: 1})

    def test_won_game_distribution_accumulates(self):
        """Branch coverage: a guess count seen before vs. a new guess count."""
        p = Player("Alice")
        p.won_game(3)
        p.won_game(3)
        p.won_game(5)
        self.assertEqual(p.guess_distribution, {3: 2, 5: 1})

    def test_won_game_rejects_zero_guesses(self):
        """Error scenario / boundary: guesses_used must be at least 1."""
        p = Player("Alice")
        with self.assertRaises(ValueError):
            p.won_game(0)
        self.assertEqual(p.wins, 0)

    def test_lost_game_resets_streak(self):
        """Statement coverage: lost_game counts the game and resets the current streak."""
        p = Player("Alice")
        p.won_game(2)
        p.won_game(4)
        p.lost_game()
        self.assertEqual((p.wins, p.games_played, p.current_streak), (2, 3, 0))

    def test_max_streak_kept_after_loss(self):
        """Branch coverage: max_streak only grows when the current streak passes it."""
        p = Player("Alice")
        p.won_game(1)
        p.won_game(1)
        p.lost_game()
        p.won_game(1)  # current streak 1 is not > max 2, so max stays 2
        self.assertEqual((p.current_streak, p.max_streak), (1, 2))

    def test_win_percentage_no_games(self):
        """Branch coverage / edge case: no division by zero before any games are played."""
        self.assertEqual(Player("Alice").win_percentage(), 0)

    def test_win_percentage_rounds(self):
        """Branch coverage: 2 wins out of 3 games rounds to 67."""
        p = Player("Alice")
        p.won_game(2)
        p.won_game(2)
        p.lost_game()
        self.assertEqual(p.win_percentage(), 67)

    def test_stats_dict(self):
        """Statement coverage: stats() returns every field, with sorted string keys for JSON."""
        p = Player("Alice")
        p.won_game(4)
        p.won_game(2)
        self.assertEqual(p.stats(), {
            "name": "Alice", "wins": 2, "games_played": 2, "win_percentage": 100,
            "current_streak": 2, "max_streak": 2, "guess_distribution": {"2": 1, "4": 1},
        })

    def test_stats_tracked_per_player(self):
        """Edge case: stats must not leak between players (no shared class attributes)."""
        p1, p2 = Player("A"), Player("B")
        p1.won_game(3)
        self.assertEqual((p2.wins, p2.guess_distribution), (0, {}))


# =============================================================================
# UNIT TESTS: WordList
# =============================================================================
class TestWordList(unittest.TestCase):
    """Branch coverage for loading, validation and random answers."""

    def setUp(self):
        self.words = WordList(SMALL_WORDS)

    def test_default_file_loads(self):
        """Statement coverage: loading from the bundled words.txt."""
        wl = WordList()
        self.assertGreater(len(wl), 100)
        self.assertTrue(all(len(w) == 5 for w in wl.words))

    def test_load_from_custom_path(self):
        """Statement coverage: loading from a file path."""
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("apple\nGRAPE\n")
        try:
            self.assertEqual(WordList(path=f.name).words, ["apple", "grape"])
        finally:
            os.remove(f.name)

    def test_words_normalized_deduplicated_and_sorted(self):
        wl = WordList(["Zebra", " crane ", "CRANE"])
        self.assertEqual(wl.words, ["crane", "zebra"])

    def test_malformed_words_filtered_out(self):
        """Branch coverage: wrong length, digits and non-ASCII letters are dropped."""
        wl = WordList(["crane", "cat", "toolong", "abc12", "cafés"])
        self.assertEqual(wl.words, ["crane"])

    def test_empty_word_list_raises(self):
        """Error scenario: a list with no usable words."""
        with self.assertRaises(ValueError):
            WordList(["cat", "dog"])

    def test_is_valid_true(self):
        self.assertTrue(self.words.is_valid("crane"))

    def test_is_valid_case_and_whitespace_insensitive(self):
        self.assertTrue(self.words.is_valid("CrAnE"))
        self.assertTrue(self.words.is_valid("  crane "))

    def test_is_valid_not_in_list(self):
        """Branch coverage: well formed but not an allowed word."""
        self.assertFalse(self.words.is_valid("bread"))

    def test_is_valid_boundaries(self):
        """Boundary/condition coverage: each reason a guess can be rejected."""
        for word in ["", "cran", "cranes", "cr4ne", "cr ne", "cr-ne"]:
            with self.subTest(word=word):
                self.assertFalse(self.words.is_valid(word))

    def test_is_valid_non_string(self):
        """Condition coverage: non-string input is rejected instead of crashing."""
        for value in [None, 12345, ["c", "r", "a", "n", "e"]]:
            with self.subTest(value=value):
                self.assertFalse(self.words.is_valid(value))

    def test_contains(self):
        self.assertIn("react", self.words)
        self.assertNotIn("bread", self.words)

    def test_random_answer_is_from_list(self):
        self.assertIn(self.words.random_answer(), self.words.words)

    def test_random_answer_seeded_is_repeatable(self):
        """Edge case: the same seed always gives the same answers (used to make tests predictable)."""
        a = [self.words.random_answer(random.Random(42)) for _ in range(3)]
        b = [self.words.random_answer(random.Random(42)) for _ in range(3)]
        self.assertEqual(a, b)

    def test_custom_word_length(self):
        wl = WordList(["cat", "dog", "crane"], word_length=3)
        self.assertEqual(wl.words, ["cat", "dog"])


# =============================================================================
# UNIT TESTS: Board
# =============================================================================
class TestBoardScore(unittest.TestCase):
    """Branch + condition coverage for Board.score, the core Wordle rule."""

    def test_all_correct(self):
        self.assertEqual(Board.score("crane", "crane"), [C, C, C, C, C])

    def test_no_matches(self):
        self.assertEqual(Board.score("pilot", "crane"), [A, A, A, A, A])

    def test_wrong_positions(self):
        """Mix of correct, present and absent letters."""
        self.assertEqual(Board.score("react", "crane"), [P, P, C, P, A])

    def test_case_insensitive(self):
        self.assertEqual(Board.score("CRANE", "crane"), [C, C, C, C, C])

    def test_duplicate_guess_letter_one_in_answer(self):
        """Edge case: guess has two E's, answer has one -> only the first E is PRESENT."""
        self.assertEqual(Board.score("speed", "abide"), [A, A, P, A, P])

    def test_duplicate_exact_match_uses_up_letter(self):
        """Edge case: an exact match uses up one E, so only one other E can be PRESENT."""
        self.assertEqual(Board.score("level", "eager"), [A, P, A, C, A])

    def test_duplicate_present_after_correct(self):
        """Condition: feedback[i] != CORRECT and the letter is still left over."""
        self.assertEqual(Board.score("sheet", "there"), [A, C, C, P, P])

    def test_length_mismatch_raises(self):
        """Error scenario: guess and answer must be the same length."""
        with self.assertRaises(ValueError):
            Board.score("cran", "crane")


class TestBoard(unittest.TestCase):
    """Statement + branch coverage for the Board's stored state."""

    def test_new_board_is_empty(self):
        board = Board()
        self.assertTrue(board.is_empty())
        self.assertFalse(board.is_full())
        self.assertEqual((board.guesses_used(), board.remaining()), (0, 6))

    def test_add_guess_stores_row_and_returns_feedback(self):
        board = Board()
        feedback = board.add_guess("REACT", "crane")
        self.assertEqual(feedback, [P, P, C, P, A])
        self.assertEqual(board.rows, [("react", [P, P, C, P, A])])

    def test_full_after_max_guesses(self):
        """Boundary: full after exactly 6 guesses, not 5."""
        board = make_board(*["pilot"] * 5)
        self.assertFalse(board.is_full())
        board.add_guess("pilot", "crane")
        self.assertTrue(board.is_full())
        self.assertEqual(board.remaining(), 0)

    def test_add_guess_to_full_board_raises(self):
        """Error scenario: a 7th row is refused and the board is unchanged."""
        board = make_board(*["pilot"] * 6)
        with self.assertRaises(ValueError):
            board.add_guess("crane", "crane")
        self.assertEqual(board.guesses_used(), 6)

    def test_custom_max_guesses(self):
        board = Board(max_guesses=2)
        board.add_guess("pilot", "crane")
        board.add_guess("pilot", "crane")
        self.assertTrue(board.is_full())

    def test_last_row_solved_empty_board(self):
        """Branch coverage: no rows yet -> False."""
        self.assertFalse(Board().last_row_solved())

    def test_last_row_solved_true_and_false(self):
        """Branch coverage: last guess all correct vs. not."""
        self.assertFalse(make_board("react").last_row_solved())
        self.assertTrue(make_board("react", "crane").last_row_solved())

    def test_last_row_solved_only_checks_latest(self):
        """Edge case: an earlier correct row does not count if the latest row is wrong."""
        board = Board()
        board.rows = [("crane", [C] * 5), ("react", [P, P, C, P, A])]
        self.assertFalse(board.last_row_solved())

    def test_str(self):
        """Statement coverage: __str__ shows each guess with G/Y/- feedback."""
        self.assertEqual(str(make_board("react", "crane")), "REACT YYGY-\nCRANE GGGGG\n")

    def test_str_empty(self):
        self.assertEqual(str(Board()), "")

    def test_clear(self):
        board = make_board("react", "pilot")
        board.clear()
        self.assertTrue(board.is_empty())

    def test_boards_do_not_share_state(self):
        """Edge case: rows is an instance attribute, so boards are independent."""
        b1, b2 = Board(), Board()
        b1.add_guess("crane", "crane")
        self.assertTrue(b2.is_empty())


# =============================================================================
# UNIT TESTS: Game
# =============================================================================
class TestGame(unittest.TestCase):
    """Statement + edge coverage for Game, with a fixed answer of 'crane'."""

    def setUp(self):
        self.words = WordList(SMALL_WORDS)
        self.player = Player("Alice")
        self.game = Game(self.player, self.words, answer="crane")

    def test_init_state(self):
        self.assertEqual(self.game.answer, "crane")
        self.assertEqual(self.game.status, "in_progress")
        self.assertFalse(self.game.is_over())
        self.assertTrue(self.game.board.is_empty())

    def test_answer_is_normalized(self):
        self.assertEqual(Game(self.player, self.words, answer="CRANE").answer, "crane")

    def test_random_answer_when_none_given(self):
        """Branch coverage: no answer -> random pick from the word list (seeded)."""
        g1 = Game(Player(), self.words, rng=random.Random(7))
        g2 = Game(Player(), self.words, rng=random.Random(7))
        self.assertIn(g1.answer, self.words.words)
        self.assertEqual(g1.answer, g2.answer)

    def test_invalid_answer_raises(self):
        """Error scenario: the answer must come from the word list."""
        with self.assertRaises(ValueError):
            Game(self.player, self.words, answer="bread")

    def test_guess_returns_feedback(self):
        self.assertEqual(self.game.guess("react"), [P, P, C, P, A])
        self.assertEqual(self.game.status, "in_progress")

    def test_win_on_correct_guess(self):
        self.game.guess("react")
        self.game.guess("crane")
        self.assertEqual(self.game.status, "won")
        self.assertTrue(self.game.is_over())
        self.assertEqual(self.player.wins, 1)
        self.assertEqual(self.player.guess_distribution, {2: 1})

    def test_loss_on_sixth_wrong_guess(self):
        """Boundary: still in progress after 5 wrong guesses, lost after the 6th."""
        for _ in range(5):
            self.game.guess("pilot")
        self.assertEqual(self.game.status, "in_progress")
        self.game.guess("pilot")
        self.assertEqual(self.game.status, "lost")
        self.assertEqual((self.player.wins, self.player.games_played), (0, 1))

    def test_invalid_guess_raises_and_uses_no_turn(self):
        """Error scenario: invalid words raise InvalidGuessError and don't use a turn."""
        for word in ["bread", "cra", "12345"]:
            with self.subTest(word=word):
                with self.assertRaises(InvalidGuessError):
                    self.game.guess(word)
        self.assertEqual(self.game.board.remaining(), 6)

    def test_invalid_guess_error_is_value_error(self):
        self.assertTrue(issubclass(InvalidGuessError, ValueError))

    def test_guess_after_win_raises(self):
        """Error scenario: no guesses once the game is over."""
        self.game.guess("crane")
        with self.assertRaises(GameOverError):
            self.game.guess("react")

    def test_guess_after_loss_raises(self):
        for _ in range(6):
            self.game.guess("pilot")
        with self.assertRaises(GameOverError):
            self.game.guess("crane")

    def test_set_up_resets_board_but_keeps_stats(self):
        self.game.guess("crane")
        self.game.set_up("react")
        self.assertEqual(self.game.status, "in_progress")
        self.assertEqual(self.game.answer, "react")
        self.assertTrue(self.game.board.is_empty())
        self.assertEqual(self.player.wins, 1)

    def test_state_hides_answer_until_over(self):
        """Branch coverage: answer is None while playing and revealed once the game ends."""
        self.game.guess("react")
        state = self.game.state()
        self.assertIsNone(state["answer"])
        self.assertEqual(state["remaining_guesses"], 5)
        self.assertEqual(state["guesses"], [{"word": "react", "feedback": [P, P, C, P, A]}])
        self.game.guess("crane")
        self.assertEqual(self.game.state()["answer"], "crane")

    def test_guess_is_case_insensitive(self):
        self.game.guess("CRANE")
        self.assertEqual(self.game.status, "won")


if __name__ == "__main__":
    unittest.main(verbosity=2)
