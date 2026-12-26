# crumbcompass-e2e-tests

End-to-end tests for CrumbCompass: Pytest + httpx against the backend API (`tests/api/`), Playwright against the website (`tests/ui/`). They test a **running** backend and web app; this repo contains no app code.

@../crumbcompass-docs/claude/WORKFLOW.md

**Public repo: nothing attack-relevant.** Never put secrets, login details (usernames, login mechanics, lockout limits, code windows), internal IDs (Supabase, Render, Vercel, Cloudflare), the alert topic, database roles or hosts, or any config that maps out how to attack production in a file, commit message, PR or issue. Secret *names* are fine, values never. Details go in the private `crumbcompass-docs`; link to them by name. Full rule: `crumbcompass-docs/claude/WORKFLOW.md`.

## Never run these against production

The tests sign up users and create bakeries, reviews and products through the API, and the `cleanup_test_data` fixture in `tests/conftest.py` is empty. **Whatever database the backend under test uses keeps that data.**

Before any run, start the backend against SQLite, not its real `.env`:

```bash
cd ../crumbcompass-backend
DATABASE_URL=sqlite:///./local.db python -m scripts.seed_local    # fresh local data
DATABASE_URL=sqlite:///./local.db RATE_LIMIT_ENABLED=false uvicorn app.main:app --port 8000
```

`RATE_LIMIT_ENABLED=false` switches off the backend's rate limits: the tests sign up, log in and post reviews far faster than a person would, and would get 429s.

Then **ask a human to confirm** this repo's `.env`: `BACKEND_URL` / `FRONTEND_URL` must be `localhost`, and its `SUPABASE_*` keys must belong to a test project. For auth and UI tests, prefer a throwaway local Supabase (README, "Auth and UI tests on your machine"), as CI does. Don't read `.env` yourself (the guard hook blocks it; it holds secrets).

## Commands

- `pip install -r requirements.txt && npm ci && npm run install:browsers`: set up.
- `pytest tests/api/`: API tests (needs the backend on `:8000`).
- `npm run test:ui`: Playwright UI tests (needs the web app on `:5173`).
- `npm run test:all`: both.

**Checks before a PR:** run the suites you changed, against a local stack, and say in the PR which suites ran and against what.

## Layout

| Path | Holds |
|---|---|
| `tests/api/` | Pytest API tests (`test_auth.py`, `test_account.py` for password and email changes, account deletion and data export, `test_bakeries.py`) |
| `tests/ui/` | Playwright specs |
| `tests/performance/` | Load and timing tests |
| `tests/conftest.py` | Fixtures: clients, test users/tokens, sample data |
| `utils/`, `scripts/` | Helpers and `run-all-tests.sh` |
| `pytest.ini` | Markers (`api`, `ui`, `smoke`, `auth`, …). `--strict-markers` is on: register new markers here |

## Pitfalls

- Fixtures and sample data must match the backend's current schemas (`../crumbcompass-backend/app/schemas/`). When a test fails on a 422, check the schema before the test.
- `.github/workflows/security.yml` runs `gitleaks` on every PR with our own rules in `.gitleaks.toml` (hard-coded passwords, Supabase/Vercel/Render/Cloudflare ids, alert-topic URLs). Test passwords come from env vars; a hit fails the PR. The rules are general patterns, never exact values.
- CI (`.github/workflows/e2e.yml`, v1 task I-3) runs three jobs on every PR, on `main` and daily: read-only `pytest -m smoke` against the staging API; `pytest tests/api -m "not auth"` against a SQLite-seeded backend checked out from `crumbcompass-backend`; and the auth API tests plus the Playwright specs (Chromium) against that backend logged in through a throwaway local Supabase (Supabase CLI in Docker) and `crumbcompass-web` on the Vite dev server. Only mark a test `smoke` if it never writes: smoke runs against staging. The UI specs use the site's real labels and roles (`getByLabel('Email:')`, the `Main navigation` links), so a copy change in the web can break them.
