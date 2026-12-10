# WordGuess

<!-- Status badges: replace OWNER/REPO with your GitHub username/repo name, then uncomment.
![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)
![Deploy](https://github.com/OWNER/REPO/actions/workflows/deploy.yml/badge.svg)
-->

A Wordle-style word game in Python. You get six tries to guess
a five-letter word; each guess shows which letters are in the right spot (green), in the word but
in the wrong spot (yellow), or not in the word (gray).

This project adds unit and integration testing, and every push is tested and
built automatically, and every merge to `main` is deployed automatically (or with one click).

## Project layout

```
wordguess/
  player.py      Player: name, wins, games played, streaks, guess distribution
  wordlist.py    WordList: allowed words, validation, random answers
  board.py       Board: stores guesses and scores them (handles duplicate letters)
  game.py        Game: ties it together - turns, win/loss, stats, new games
  app.py         Flask web layer (play page + JSON API)
  words.txt      word list
Tests/
  test_wordguess.py    unit tests (Player, WordList, Board, Game)
  test_integration.py  integration tests (full games + full games over HTTP)
.github/workflows/
  ci.yml         test + coverage + Docker build on every push / pull request
  deploy.yml     build image -> push to GHCR -> deploy to Render -> smoke test
Dockerfile
```

## Run it locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m wordguess.app         # then open http://localhost:5000
```

## Tests and coverage

```bash
python -m unittest discover -s Tests -v       # or: python -m pytest Tests -v

coverage run -m unittest discover -s Tests    # branch coverage is on in .coveragerc
coverage report                               # fails if coverage < 75%
coverage html                                 # detailed report in htmlcov/index.html
```

- **Unit tests** (`Tests/test_wordguess.py`): each class tested on its own for statement, branch,
  condition and boundary coverage. Docstrings name the coverage each test targets.
- **Integration tests** (`Tests/test_integration.py`): 16 tests. `TestIntegration` plays complete
  games with real `Player`, `WordList`, `Board` and `Game` objects; `TestWebIntegration` plays
  complete games through the Flask API with Flask's test client.

## API

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| GET | `/` | | Browser page to play the game |
| GET | `/health` | | `{"status": "ok", "version": ...}` |
| POST | `/games` | `{"name": "Alice"}` | New game (201) |
| GET | `/games/<id>` | | Game state |
| POST | `/games/<id>/guesses` | `{"guess": "crane"}` | Feedback + state; 400 invalid word, 409 game over |
| GET | `/players/<name>` | | Player stats |

## CI/CD pipeline

1. **Push / pull request → `ci.yml`**: install, run all tests under branch coverage, fail below
   75%, upload the coverage report, build the Docker image and check that it starts healthy.
2. **Merge to `main` → `deploy.yml`** (starts when CI passes): re-run tests, build the image
   tagged with the commit SHA, push it to GitHub Container Registry, trigger Render's deploy
   hook for that exact image, then poll the live `/health` until it reports the new version.
3. **One-click deployment**: Actions tab → **Deploy** → **Run workflow**.

Rollback: every image is tagged with its commit SHA, so an older version can be redeployed from
Render (or by re-running an older Deploy run).
