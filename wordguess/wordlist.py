import os
import random

WORD_LENGTH = 5
DEFAULT_PATH = os.path.join(os.path.dirname(__file__), "words.txt")


class WordList:
    def __init__(self, words=None, path=DEFAULT_PATH, word_length=WORD_LENGTH):
        self.word_length = word_length
        if words is None:
            with open(path, encoding="utf-8") as f:
                words = f.read().split()
        self.words = sorted({self.normalize(w) for w in words if self._is_well_formed(w)})
        if not self.words:
            raise ValueError(f"word list has no {word_length}-letter words")

    def __len__(self):
        return len(self.words)

    def __contains__(self, word):
        return self.is_valid(word)

    @staticmethod
    def normalize(word):
        return word.strip().lower()

    def _is_well_formed(self, word):
        word = self.normalize(word)
        return len(word) == self.word_length and word.isalpha() and word.isascii()

    def is_valid(self, word):
        if not isinstance(word, str) or not self._is_well_formed(word):
            return False
        return self.normalize(word) in self.words

    def random_answer(self, rng=None):
        return (rng or random).choice(self.words)
