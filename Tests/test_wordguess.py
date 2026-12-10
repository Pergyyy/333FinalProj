import os
import random
import sys
import unittest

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
    board = Board()
    for g in guesses:
        board.add_guess(g, answer)
    return board

class TestPlayer(unittest.TestCase):

    def test_init_defaults(self):
        p = Player()
        self.assertEqual(p.name, "")
        self.assertEqual((p.wins, p.games_played, p.current_streak, p.max_streak), (0, 0, 0, 0))
        self.assertEqual(p.guess_distribution, {})

    def test_init_with_name(self):
        self.assertEqual(Player("Alice").name, "Alice")

    def test_str_returns_name(self):
        self.assertEqual(str(Player("Bob")), "Bob")

    def test_won_game_updates_stats_and_returns_name(self):
        p = Player("Alice")
        self.assertEqual(p.won_game(3), "Alice")
        self.assertEqual((p.wins, p.games_played, p.current_streak), (1, 1, 1))
        self.assertEqual(p.guess_distribution, {3: 1})

    def test_won_game_distribution_accumulates(self):
        p = Player("Alice")
        p.won_game(3)
        p.won_game(3)
        p.won_game(5)
        self.assertEqual(p.guess_distribution, {3: 2, 5: 1})

    def test_won_game_rejects_zero_guesses(self):
        p = Player("Alice")
        with self.assertRaises(ValueError):
            p.won_game(0)
        self.assertEqual(p.wins, 0)

    def test_lost_game_resets_streak(self):
        p = Player("Alice")
        p.won_game(2)
        p.won_game(4)
        p.lost_game()
        self.assertEqual((p.wins, p.games_played, p.current_streak), (2, 3, 0))

    def test_max_streak_kept_after_loss(self):
        p = Player("Alice")
        p.won_game(1)
        p.won_game(1)
        p.lost_game()
        p.won_game(1)
        self.assertEqual((p.current_streak, p.max_streak), (1, 2))

    def test_win_percentage_no_games(self):
        self.assertEqual(Player("Alice").win_percentage(), 0)

    def test_win_percentage_rounds(self):
        p = Player("Alice")
        p.won_game(2)
        p.won_game(2)
        p.lost_game()
        self.assertEqual(p.win_percentage(), 67)

    def test_stats_dict(self):
        p = Player("Alice")
        p.won_game(4)
        p.won_game(2)
        self.assertEqual(p.stats(), {
            "name": "Alice", "wins": 2, "games_played": 2, "win_percentage": 100,
            "current_streak": 2, "max_streak": 2, "guess_distribution": {"2": 1, "4": 1},
        })

    def test_stats_tracked_per_player(self):
        p1, p2 = Player("A"), Player("B")
        p1.won_game(3)
        self.assertEqual((p2.wins, p2.guess_distribution), (0, {}))

class TestWordList(unittest.TestCase):
    def setUp(self):
        self.words = WordList(SMALL_WORDS)

    def test_default_file_loads(self):
        wl = WordList()
        self.assertGreater(len(wl), 100)
        self.assertTrue(all(len(w) == 5 for w in wl.words))

    def test_load_from_custom_path(self):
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
        wl = WordList(["crane", "cat", "toolong", "abc12", "cafés"])
        self.assertEqual(wl.words, ["crane"])

    def test_empty_word_list_raises(self):
        with self.assertRaises(ValueError):
            WordList(["cat", "dog"])

    def test_is_valid_true(self):
        self.assertTrue(self.words.is_valid("crane"))

    def test_is_valid_case_and_whitespace_insensitive(self):
        self.assertTrue(self.words.is_valid("CrAnE"))
        self.assertTrue(self.words.is_valid("  crane "))

    def test_is_valid_not_in_list(self):
        self.assertFalse(self.words.is_valid("bread"))

    def test_is_valid_boundaries(self):
        for word in ["", "cran", "cranes", "cr4ne", "cr ne", "cr-ne"]:
            with self.subTest(word=word):
                self.assertFalse(self.words.is_valid(word))

    def test_is_valid_non_string(self):
        for value in [None, 12345, ["c", "r", "a", "n", "e"]]:
            with self.subTest(value=value):
                self.assertFalse(self.words.is_valid(value))

    def test_contains(self):
        self.assertIn("react", self.words)
        self.assertNotIn("bread", self.words)

    def test_random_answer_is_from_list(self):
        self.assertIn(self.words.random_answer(), self.words.words)

    def test_random_answer_seeded_is_repeatable(self):
        a = [self.words.random_answer(random.Random(42)) for _ in range(3)]
        b = [self.words.random_answer(random.Random(42)) for _ in range(3)]
        self.assertEqual(a, b)

    def test_custom_word_length(self):
        wl = WordList(["cat", "dog", "crane"], word_length=3)
        self.assertEqual(wl.words, ["cat", "dog"])

class TestBoardScore(unittest.TestCase):
    def test_all_correct(self):
        self.assertEqual(Board.score("crane", "crane"), [C, C, C, C, C])

    def test_no_matches(self):
        self.assertEqual(Board.score("pilot", "crane"), [A, A, A, A, A])

    def test_wrong_positions(self):
        self.assertEqual(Board.score("react", "crane"), [P, P, C, P, A])

    def test_case_insensitive(self):
        self.assertEqual(Board.score("CRANE", "crane"), [C, C, C, C, C])

    def test_duplicate_guess_letter_one_in_answer(self):
        self.assertEqual(Board.score("speed", "abide"), [A, A, P, A, P])

    def test_duplicate_exact_match_uses_up_letter(self):
        self.assertEqual(Board.score("level", "eager"), [A, P, A, C, A])

    def test_duplicate_present_after_correct(self):
        self.assertEqual(Board.score("sheet", "there"), [A, C, C, P, P])

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            Board.score("cran", "crane")


class TestBoard(unittest.TestCase):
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
        board = make_board(*["pilot"] * 5)
        self.assertFalse(board.is_full())
        board.add_guess("pilot", "crane")
        self.assertTrue(board.is_full())
        self.assertEqual(board.remaining(), 0)

    def test_add_guess_to_full_board_raises(self):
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
        self.assertFalse(Board().last_row_solved())

    def test_last_row_solved_true_and_false(self):
        self.assertFalse(make_board("react").last_row_solved())
        self.assertTrue(make_board("react", "crane").last_row_solved())

    def test_last_row_solved_only_checks_latest(self):
        board = Board()
        board.rows = [("crane", [C] * 5), ("react", [P, P, C, P, A])]
        self.assertFalse(board.last_row_solved())

    def test_str(self):
        self.assertEqual(str(make_board("react", "crane")), "REACT YYGY-\nCRANE GGGGG\n")

    def test_str_empty(self):
        self.assertEqual(str(Board()), "")

    def test_clear(self):
        board = make_board("react", "pilot")
        board.clear()
        self.assertTrue(board.is_empty())

    def test_boards_do_not_share_state(self):
        b1, b2 = Board(), Board()
        b1.add_guess("crane", "crane")
        self.assertTrue(b2.is_empty())

class TestGame(unittest.TestCase):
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
        g1 = Game(Player(), self.words, rng=random.Random(7))
        g2 = Game(Player(), self.words, rng=random.Random(7))
        self.assertIn(g1.answer, self.words.words)
        self.assertEqual(g1.answer, g2.answer)

    def test_invalid_answer_raises(self):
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
        for _ in range(5):
            self.game.guess("pilot")
        self.assertEqual(self.game.status, "in_progress")
        self.game.guess("pilot")
        self.assertEqual(self.game.status, "lost")
        self.assertEqual((self.player.wins, self.player.games_played), (0, 1))

    def test_invalid_guess_raises_and_uses_no_turn(self):
        for word in ["bread", "cra", "12345"]:
            with self.subTest(word=word):
                with self.assertRaises(InvalidGuessError):
                    self.game.guess(word)
        self.assertEqual(self.game.board.remaining(), 6)

    def test_invalid_guess_error_is_value_error(self):
        self.assertTrue(issubclass(InvalidGuessError, ValueError))

    def test_guess_after_win_raises(self):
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
