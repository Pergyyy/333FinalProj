class Player:
    def __init__(self, name=""):
        self.name = name
        self.wins = 0
        self.games_played = 0
        self.current_streak = 0
        self.max_streak = 0
        self.guess_distribution = {}

    def __str__(self):
        return self.name

    def won_game(self, guesses_used):
        if guesses_used < 1:
            raise ValueError("guesses_used must be at least 1")
        self.wins += 1
        self.games_played += 1
        self.current_streak += 1
        if self.current_streak > self.max_streak:
            self.max_streak = self.current_streak
        self.guess_distribution[guesses_used] = self.guess_distribution.get(guesses_used, 0) + 1
        return self.name

    def lost_game(self):
        self.games_played += 1
        self.current_streak = 0

    def win_percentage(self):
        if self.games_played == 0:
            return 0
        return round(100 * self.wins / self.games_played)

    def stats(self):
        return {
            "name": self.name,
            "wins": self.wins,
            "games_played": self.games_played,
            "win_percentage": self.win_percentage(),
            "current_streak": self.current_streak,
            "max_streak": self.max_streak,
            "guess_distribution": {str(k): v for k, v in sorted(self.guess_distribution.items())},
        }
