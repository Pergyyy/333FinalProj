"""Flask web layer: lets WordGuess be deployed and played over HTTP.

Routes
    GET  /                      simple page to play in a browser
    GET  /health                health check used by the deploy smoke test
    POST /games                 start a game          body: {"name": "Alice"}
    GET  /games/<id>            current game state
    POST /games/<id>/guesses    submit a guess        body: {"guess": "crane"}
    GET  /players/<name>        a player's stats
"""

import os
import uuid

from flask import Flask, jsonify, request

from wordguess.game import Game, GameOverError, InvalidGuessError
from wordguess.player import Player
from wordguess.wordlist import WordList


def create_app(word_list=None, rng=None, answer=None):
    """Build the app. Tests pass a fixed `answer` (or a seeded `rng`) for predictable games."""
    app = Flask(__name__)
    words = word_list or WordList()
    games = {}
    players = {}

    def error(message, status):
        return jsonify({"error": message}), status

    def get_game(game_id):
        return games.get(game_id)

    @app.get("/health")
    def health():
        return jsonify({
            "status": "ok",
            "version": os.environ.get("APP_VERSION", "dev"),
            "words": len(words),
        })

    @app.post("/games")
    def start_game():
        body = request.get_json(silent=True) or {}
        name = str(body.get("name") or "Player").strip()[:30] or "Player"
        player = players.setdefault(name, Player(name))
        game = Game(player, words, answer=answer, rng=rng)
        game_id = uuid.uuid4().hex
        games[game_id] = game
        return jsonify({"id": game_id, **game.state()}), 201

    @app.get("/games/<game_id>")
    def game_state(game_id):
        game = get_game(game_id)
        if game is None:
            return error("game not found", 404)
        return jsonify({"id": game_id, **game.state()})

    @app.post("/games/<game_id>/guesses")
    def make_guess(game_id):
        game = get_game(game_id)
        if game is None:
            return error("game not found", 404)
        body = request.get_json(silent=True) or {}
        guess = body.get("guess")
        if not isinstance(guess, str):
            return error("request body must include a 'guess' string", 400)
        try:
            feedback = game.guess(guess)
        except InvalidGuessError as e:
            return error(str(e), 400)
        except GameOverError as e:
            return error(str(e), 409)
        return jsonify({"id": game_id, "feedback": feedback, **game.state()})

    @app.get("/players/<name>")
    def player_stats(name):
        player = players.get(name)
        if player is None:
            return error("player not found", 404)
        return jsonify(player.stats())

    @app.get("/")
    def index():
        return INDEX_HTML

    return app


INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WordGuess V2 Updates</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 420px; margin: 40px auto; padding: 0 16px; text-align: center; }
  .row { display: flex; gap: 6px; justify-content: center; margin: 6px 0; }
  .tile { width: 52px; height: 52px; border: 2px solid #ccc; display: flex; align-items: center;
          justify-content: center; font-size: 26px; font-weight: bold; text-transform: uppercase; }
  .correct { background: #6aaa64; border-color: #6aaa64; color: #fff; }
  .present { background: #c9b458; border-color: #c9b458; color: #fff; }
  .absent  { background: #787c7e; border-color: #787c7e; color: #fff; }
  input, button { font-size: 18px; padding: 8px; margin: 4px; }
  #msg { min-height: 24px; margin: 12px 0; }
</style>
</head>
<body>
<h1>WordGuess</h1>
<div id="board"></div>
<form id="form">
  <input id="guess" maxlength="5" autocomplete="off" placeholder="5-letter word" autofocus>
  <button>Guess</button>
</form>
<div id="msg"></div>
<button id="new">New game</button>
<script>
let gameId = null;
const $ = id => document.getElementById(id);

function render(state) {
  const rows = state.guesses.map(g =>
    '<div class="row">' + [...g.word].map((ch, i) =>
      `<div class="tile ${g.feedback[i]}">${ch}</div>`).join('') + '</div>');
  for (let i = 0; i < state.remaining_guesses; i++)
    rows.push('<div class="row">' + '<div class="tile"></div>'.repeat(5) + '</div>');
  $('board').innerHTML = rows.join('');
  if (state.status === 'won') $('msg').textContent = 'You got it!';
  else if (state.status === 'lost') $('msg').textContent = 'Out of guesses. The word was ' + state.answer.toUpperCase();
}

async function newGame() {
  const res = await fetch('/games', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  const state = await res.json();
  gameId = state.id;
  $('msg').textContent = '';
  render(state);
}

$('form').addEventListener('submit', async e => {
  e.preventDefault();
  const res = await fetch(`/games/${gameId}/guesses`, {method: 'POST',
    headers: {'Content-Type': 'application/json'}, body: JSON.stringify({guess: $('guess').value})});
  const data = await res.json();
  if (!res.ok) { $('msg').textContent = data.error; return; }
  $('guess').value = '';
  $('msg').textContent = '';
  render(data);
});
$('new').addEventListener('click', newGame);
newGame();
</script>
</body>
</html>
"""

# Module-level app for gunicorn: `gunicorn wordguess.app:app`
app = create_app()

if __name__ == "__main__":  # pragma: no cover - local development only
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
