from wordguess.board import Board

IN_PROGRESS = "in_progress"
WON = "won"
LOST = "lost"


class InvalidGuessError(ValueError):
    """The guess is not an allowed word. It does not use up a turn."""

class GameOverError(Exception):
    """A guess was made after the game already ended."""

class Game:
    def __init__(self, player, word_list, answer=None, rng=None, max_guesses=6):
        self.player = player
        self.word_list = word_list
        self.rng = rng
        self.board = Board(max_guesses)
        self.answer = None
        self.status = IN_PROGRESS
        self.set_up(answer)

    def set_up(self, answer=None):
        if answer is None:
            answer = self.word_list.random_answer(self.rng)
        elif not self.word_list.is_valid(answer):
            raise ValueError(f"answer {answer!r} is not in the word list")
        self.answer = self.word_list.normalize(answer)
        self.board.clear()
        self.status = IN_PROGRESS

    def is_over(self):
        return self.status != IN_PROGRESS

    def guess(self, word):
        if self.is_over():
            raise GameOverError("the game is over; call set_up() to play again")
        if not self.word_list.is_valid(word):
            raise InvalidGuessError(f"{word!r} is not a valid {self.word_list.word_length}-letter word")

        feedback = self.board.add_guess(self.word_list.normalize(word), self.answer)
        if self.board.last_row_solved():
            self.status = WON
            self.player.won_game(self.board.guesses_used())
        elif self.board.is_full():
            self.status = LOST
            self.player.lost_game()
        return feedback

    def state(self):
        return {
            "status": self.status,
            "guesses": [{"word": w, "feedback": f} for w, f in self.board.rows],
            "remaining_guesses": self.board.remaining(),
            "answer": self.answer if self.is_over() else None,
            "player": self.player.stats(),
        }
