import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from wordguess import CORRECT, Game, GameOverError, InvalidGuessError, Player, WordList  # noqa: E402
from wordguess.app import create_app  # noqa: E402

ANSWER = "crane"


class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.words = WordList()
        self.player = Player("Alice")
        self.game = Game(self.player, self.words, answer=ANSWER)

    def play(self, guesses):
        for g in guesses:
            self.game.guess(g)
            if self.game.is_over():
                break
        return self.player.name if self.game.status == "won" else None

    def test_win_in_a_few_guesses(self):
        winner = self.play(["pilot", "react", "crane"])
        self.assertEqual(winner, "Alice")
        self.assertEqual(self.player.wins, 1)
        self.assertEqual([w for w, _ in self.game.board.rows], ["pilot", "react", "crane"])
        self.assertEqual(str(self.game.board), "PILOT -----\nREACT YYGY-\nCRANE GGGGG\n")
        self.assertEqual(self.player.guess_distribution, {3: 1})

    def test_loss_after_six_wrong_guesses(self):
        self.player.won_game(4)
        winner = self.play(["pilot", "react", "house", "music", "tiger", "zebra"])
        self.assertIsNone(winner)
        self.assertEqual(self.game.status, "lost")
        self.assertTrue(self.game.board.is_full())
        self.assertEqual(self.player.current_streak, 0)
        self.assertEqual(self.game.state()["answer"], ANSWER)

    def test_invalid_guess_mid_game(self):
        self.game.guess("pilot")
        with self.assertRaises(InvalidGuessError):
            self.game.guess("xyzzy")
        self.assertEqual(self.game.board.guesses_used(), 1)
        self.game.guess("crane")
        self.assertEqual(self.game.status, "won")
        self.assertEqual(self.player.guess_distribution, {2: 1})

    def test_multiple_games_track_stats(self):
        self.play(["crane"])
        self.game.set_up("house")
        self.play(["pilot", "mouse", "house"])
        self.game.set_up("tiger")
        self.play(["pilot", "react", "crane", "music", "zebra", "house"])
        stats = self.player.stats()
        self.assertEqual((stats["wins"], stats["games_played"]), (2, 3))
        self.assertEqual((stats["current_streak"], stats["max_streak"]), (0, 2))
        self.assertEqual(stats["win_percentage"], 67)
        self.assertEqual(stats["guess_distribution"], {"1": 1, "3": 1})

    def test_win_on_last_guess(self):
        winner = self.play(["pilot", "react", "house", "music", "tiger", "crane"])
        self.assertEqual(winner, "Alice")
        self.assertTrue(self.game.board.is_full())
        self.assertEqual((self.player.wins, self.player.games_played), (1, 1))
        self.assertEqual(self.player.guess_distribution, {6: 1})

    def test_no_guesses_after_game_over_then_new_game(self):
        self.play(["crane"])
        with self.assertRaises(GameOverError):
            self.game.guess("react")
        self.game.set_up("react")
        self.assertEqual(self.game.guess("react"), [CORRECT] * 5)
        self.assertEqual(self.player.wins, 2)


class TestWebIntegration(unittest.TestCase):
    def setUp(self):
        self.client = create_app(answer=ANSWER).test_client()

    def start(self, name="Alice"):
        res = self.client.post("/games", json={"name": name})
        self.assertEqual(res.status_code, 201)
        return res.get_json()["id"]

    def guess(self, game_id, word):
        return self.client.post(f"/games/{game_id}/guesses", json={"guess": word})

    def test_full_game_won_over_http(self):
        game_id = self.start()
        first = self.guess(game_id, "react").get_json()
        self.assertEqual(first["status"], "in_progress")
        self.assertIsNone(first["answer"])
        final = self.guess(game_id, "crane").get_json()
        self.assertEqual(final["status"], "won")
        self.assertEqual(final["feedback"], [CORRECT] * 5)
        self.assertEqual(final["answer"], ANSWER)
        self.assertEqual(final["player"]["wins"], 1)

    def test_invalid_guess_then_continue_over_http(self):
        game_id = self.start()
        res = self.guess(game_id, "xyzzy")
        self.assertEqual(res.status_code, 400)
        self.assertIn("error", res.get_json())
        state = self.client.get(f"/games/{game_id}").get_json()
        self.assertEqual(state["remaining_guesses"], 6)
        self.assertEqual(self.guess(game_id, "crane").get_json()["status"], "won")

    def test_game_over_returns_409(self):
        game_id = self.start()
        self.guess(game_id, "crane")
        self.assertEqual(self.guess(game_id, "react").status_code, 409)

    def test_player_stats_persist_across_games(self):
        for _ in range(2):
            self.guess(self.start("Bob"), "crane")
        stats = self.client.get("/players/Bob").get_json()
        self.assertEqual((stats["wins"], stats["games_played"], stats["current_streak"]), (2, 2, 2))

    def test_unknown_ids_return_404(self):
        self.assertEqual(self.client.get("/games/nope").status_code, 404)
        self.assertEqual(self.guess("nope", "crane").status_code, 404)
        self.assertEqual(self.client.get("/players/Nobody").status_code, 404)

    def test_missing_guess_in_body_returns_400(self):
        game_id = self.start()
        for body in [{}, {"guess": 12345}]:
            with self.subTest(body=body):
                self.assertEqual(self.client.post(f"/games/{game_id}/guesses", json=body).status_code, 400)

    def test_default_player_name(self):
        for body in [None, {"name": "   "}]:
            with self.subTest(body=body):
                res = self.client.post("/games", json=body) if body else self.client.post("/games")
                self.assertEqual(res.get_json()["player"]["name"], "Player")

    def test_random_answer_without_fixed_answer(self):
        client = create_app().test_client()
        state = client.post("/games", json={}).get_json()
        self.assertEqual(state["status"], "in_progress")
        self.assertEqual(state["remaining_guesses"], 6)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "ok")
        self.assertGreater(res.get_json()["words"], 100)

    def test_index_page(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"WordGuess", res.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
