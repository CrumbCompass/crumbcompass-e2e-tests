# crumbcompass-e2e-tests

End-to-end tests for CrumbCompass: Pytest + httpx against the backend API (`tests/api/`), Playwright against the website (`tests/ui/`). They test a **running** backend and web app; this repo contains no app code.

@../crumbcompass-docs/claude/WORKFLOW.md

## Never run these against production

The tests sign up users and create bakeries, reviews and products through the API, and the `cleanup_test_data` fixture in `tests/conftest.py` is empty. **Whatever database the backend under test uses keeps that data.**

Before any run, start the backend against SQLite, not its real `.env`:

```bash
cd ../crumbcompass-backend
DATABASE_URL=sqlite:///./local.db python -m scripts.seed_local    # fresh local data
DATABASE_URL=sqlite:///./local.db RATE_LIMIT_ENABLED=false uvicorn app.main:app --port 8000
```

`RATE_LIMIT_ENABLED=false` switches off the backend's rate limits: the tests sign up, log in and post reviews far faster than a person would, and would get 429s.

Then **ask a human to confirm** this repo's `.env`: `BACKEND_URL` / `FRONTEND_URL` must be `localhost`, and its `SUPABASE_*` keys must belong to a test project. Don't read `.env` yourself (the guard hook blocks it; it holds secrets).

## Commands

- `pip install -r requirements.txt && npm ci && npm run install:browsers`: set up.
- `pytest tests/api/`: API tests (needs the backend on `:8000`).
- `npm run test:ui`: Playwright UI tests (needs the web app on `:5173`).
- `npm run test:all`: both.

**Checks before a PR:** run the suites you changed, against a local stack, and say in the PR which suites ran and against what.

## Layout

| Path | Holds |
|---|---|
| `tests/api/` | Pytest API tests (`test_auth.py`, `test_bakeries.py`) |
| `tests/ui/` | Playwright specs |
| `tests/performance/` | Load and timing tests |
| `tests/conftest.py` | Fixtures: clients, test users/tokens, sample data |
| `utils/`, `scripts/` | Helpers and `run-all-tests.sh` |
| `pytest.ini` | Markers (`api`, `ui`, `smoke`, `auth`, …). `--strict-markers` is on: register new markers here |

## Pitfalls

- Fixtures and sample data must match the backend's current schemas (`../crumbcompass-backend/app/schemas/`). When a test fails on a 422, check the schema before the test.
- CI (`.github/workflows/e2e.yml`, STATUS I-3) runs two things on every PR, on `main` and daily: read-only `pytest -m smoke` against the staging API, and `pytest tests/api -m "not auth"` against a SQLite-seeded backend checked out from `crumbcompass-backend`. Only mark a test `smoke` if it never writes: smoke runs against staging. Auth and UI tests are not in CI yet (they need a Supabase test project, H-8).
