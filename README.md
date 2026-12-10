# WordGuess

<!-- Status badges: replace OWNER/REPO with your GitHub username/repo name, then uncomment.
![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)
![Deploy](https://github.com/OWNER/REPO/actions/workflows/deploy.yml/badge.svg)
-->

A Wordle-style word game in Python, built for the CS333 final project. You get six tries to guess
a five-letter word; each guess shows which letters are in the right spot (green), in the word but
in the wrong spot (yellow), or not in the word (gray).

The project adds unit and integration testing and a DevOps pipeline: every push is tested and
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

## One-time setup (GitHub + Render)

1. **Create the GitHub repo** and push this folder to `main`. The CI workflow runs right away.
   The first Deploy run will push the image to GHCR and then stop at the Render step, because
   Render isn't set up yet. That's expected.
2. **Make the image public**: on GitHub, your profile → **Packages** → the `wordguess` package
   (named after the repo) → **Package settings** → **Change visibility** → **Public**.
   (Or keep it private and add a GHCR credential in Render.)
3. **Create the Render service**: Render Dashboard → **New** → **Web Service** → **Existing Image**
   → image URL `ghcr.io/<your-username>/<repo-name>:latest` (all lowercase) → Free plan.
   Under Advanced, set the **Health Check Path** to `/health`.
4. **Connect GitHub to Render** (repo **Settings** → **Secrets and variables** → **Actions**):
   - Secret `RENDER_DEPLOY_HOOK_URL`: from Render service **Settings** → **Deploy Hook**.
   - Variable (Variables tab) `RENDER_APP_URL`: your app's URL, e.g. `https://wordguess-xyz.onrender.com`
     (no trailing slash).
5. **Protect `main`**: repo **Settings** → **Branches** (or **Rules → Rulesets**) → add a rule
   for `main`: require a pull request before merging, and require the status checks
   **Unit + integration tests (coverage >= 75%)** and **Build Docker image** to pass.
6. Run **Actions → Deploy → Run workflow** once to confirm the full deployment works.

The Render free plan sleeps after inactivity, so the first request after a while can take
about a minute; the deploy smoke test waits up to 10 minutes for this.
