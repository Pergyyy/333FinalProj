CORRECT = "correct"
PRESENT = "present"
ABSENT = "absent"

SYMBOLS = {CORRECT: "G", PRESENT: "Y", ABSENT: "-"}


class Board:
    def __init__(self, max_guesses=6):
        self.max_guesses = max_guesses
        self.rows = []

    def __str__(self):
        return "".join(
            f"{guess.upper()} {''.join(SYMBOLS[f] for f in feedback)}\n"
            for guess, feedback in self.rows
        )

    @staticmethod
    def score(guess, answer):
        if len(guess) != len(answer):
            raise ValueError("guess and answer must be the same length")
        guess, answer = guess.lower(), answer.lower()
        feedback = [ABSENT] * len(guess)
        remaining = {}

        for i, (g, a) in enumerate(zip(guess, answer)):
            if g == a:
                feedback[i] = CORRECT
            else:
                remaining[a] = remaining.get(a, 0) + 1

        for i, g in enumerate(guess):
            if feedback[i] != CORRECT and remaining.get(g, 0) > 0:
                feedback[i] = PRESENT
                remaining[g] -= 1
        return feedback

    def add_guess(self, guess, answer):
        if self.is_full():
            raise ValueError("board is full")
        feedback = self.score(guess, answer)
        self.rows.append((guess.lower(), feedback))
        return feedback

    def guesses_used(self):
        return len(self.rows)

    def remaining(self):
        return self.max_guesses - len(self.rows)

    def is_full(self):
        return len(self.rows) >= self.max_guesses

    def is_empty(self):
        return len(self.rows) == 0

    def last_row_solved(self):
        if self.is_empty():
            return False
        return all(f == CORRECT for f in self.rows[-1][1])

    def clear(self):
        self.rows = []
