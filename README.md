# CrumbCompass E2E Integration Tests

**Purpose**: End-to-end integration testing for the CrumbCompass polyrepo architecture

**Tests**: Backend API + Frontend UI + Cross-service integration

## Repository Overview

This repository contains all integration and end-to-end tests for the CrumbCompass platform, testing the interaction between:

- **Backend API** ([crumbcompass-backend](https://github.com/MortenBeck/crumbcompass-backend)) - FastAPI + PostgreSQL + Supabase Auth
- **Frontend Web** ([crumbcompass-web](https://github.com/CrumbCompass/crumbcompass-web)) - React + Vite
- **iOS App** (future)
- **Android App** (future)

## Test Categories

### 1. API Integration Tests (`/tests/api/`)
Python-based tests using `pytest` and `httpx` to test backend API endpoints:
- Authentication flows
- CRUD operations
- Data validation
- Error handling
- Performance benchmarks

### 2. UI E2E Tests (`/tests/ui/`)
Browser automation tests using Playwright:
- User registration and login
- Bakery browsing and search
- Review creation and editing
- Admin panel operations
- Cross-browser compatibility

### 3. Performance Tests (`/tests/performance/`)
Load testing and benchmarking:
- Response time measurements
- Concurrent user simulation
- Database query optimization validation
- Caching effectiveness

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Backend and Frontend repositories cloned locally
- Supabase project configured

### Installation

```bash
# Clone this repository
git clone https://github.com/CrumbCompass/crumbcompass-e2e-tests.git
cd crumbcompass-e2e-tests

# Install Python dependencies (API tests)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Install Node dependencies (UI tests)
npm install
```

### Configuration

Create a `.env` file in the root directory:

```bash
# Backend API Configuration
BACKEND_URL=http://localhost:8000
BACKEND_API_URL=http://localhost:8000/api/v1

# Frontend Configuration
FRONTEND_URL=http://localhost:5173

# Supabase Test Environment
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_your-key

# Test User Credentials (created automatically in test DB)
TEST_USER_EMAIL=test@crumbcompass.com
TEST_USER_PASSWORD=REDACTED-test-password
TEST_ADMIN_EMAIL=e2e-admin@example.com
TEST_ADMIN_PASSWORD=REDACTED-test-password

# Database (for setup/teardown)
DATABASE_URL=postgresql://postgres:password@localhost:5432/crumbcompass_test
```

### Running Tests

```bash
# Run all API integration tests
pytest tests/api/ -v

# Run all UI E2E tests
npm run test:ui

# Run performance tests
pytest tests/performance/ -v

# Run specific test file
pytest tests/api/test_auth.py -v

# Run with coverage report
pytest --cov=tests --cov-report=html

# Run tests in parallel (faster)
pytest -n auto

# Run UI tests in headed mode (see browser)
npm run test:ui:headed
```

### Test Reports

Test results are saved to:
- `reports/api/` - API test results and coverage
- `reports/ui/` - Playwright test results with screenshots/videos
- `reports/performance/` - Performance benchmark results

## Directory Structure

```
crumbcompass-e2e-tests/
├── .env.example              # Environment template
├── .gitignore                # Git ignore rules
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── package.json              # Node dependencies
├── pytest.ini                # Pytest configuration
├── playwright.config.js      # Playwright configuration
│
├── scripts/                  # Utility scripts
│   ├── start-services.sh     # Start backend + frontend
│   ├── stop-services.sh      # Stop all services
│   ├── setup-test-db.sh      # Initialize test database
│   └── run-all-tests.sh      # Run complete test suite
│
├── tests/
│   ├── api/                  # API integration tests
│   │   ├── conftest.py       # Pytest fixtures
│   │   ├── test_auth.py      # Authentication tests
│   │   ├── test_bakeries.py  # Bakery CRUD tests
│   │   ├── test_reviews.py   # Review CRUD tests
│   │   ├── test_products.py  # Product tests
│   │   ├── test_categories.py # Category tests
│   │   └── test_users.py     # User management tests
│   │
│   ├── ui/                   # UI E2E tests (Playwright)
│   │   ├── fixtures/         # Playwright fixtures
│   │   ├── auth.spec.js      # Login/signup flows
│   │   ├── bakeries.spec.js  # Bakery browsing
│   │   ├── reviews.spec.js   # Review creation
│   │   └── admin.spec.js     # Admin panel tests
│   │
│   └── performance/          # Performance tests
│       ├── test_load.py      # Load testing
│       ├── test_response_times.py # Latency benchmarks
│       └── test_caching.py   # Cache effectiveness
│
├── utils/                    # Helper utilities
│   ├── api_client.py         # API test client
│   ├── test_data.py          # Test data generators
│   └── db_helpers.py         # Database utilities
│
└── reports/                  # Test result reports
    ├── api/                  # API test reports
    ├── ui/                   # UI test reports
    └── performance/          # Performance reports
```

## Test Data Management

### Fixtures and Test Data

Tests use a combination of:
1. **Pytest fixtures** - For API tests, creates test users, bakeries, etc.
2. **Playwright fixtures** - For UI tests, handles authentication state
3. **Factory functions** - Generate realistic test data
4. **Database seeding** - Pre-populate test database with sample data

### Database Isolation

The tests sign up users and create bakeries, reviews and products, and nothing cleans them up (`cleanup_test_data` in `tests/conftest.py` is empty). Whatever database the backend under test uses keeps that data, so:

1. Start the backend against a throwaway SQLite database, never its real `.env`:
   `DATABASE_URL=sqlite:///./local.db python -m scripts.seed_local`, then
   `DATABASE_URL=sqlite:///./local.db RATE_LIMIT_ENABLED=false uvicorn app.main:app --port 8000` (in `crumbcompass-backend`; the flag switches off its rate limits, which the tests would hit).
2. Point `BACKEND_URL` / `FRONTEND_URL` in `.env` at `localhost`.

**Never run tests against the production database!**

## CI/CD Integration

[`.github/workflows/e2e.yml`](.github/workflows/e2e.yml) runs on every PR, on pushes to `main`, daily at 05:30 UTC, and by hand:

| Job | What it runs |
|---|---|
| `staging smoke` | `pytest -m smoke`: read-only API checks against the staging backend on Render. Only mark a test `smoke` if it never writes. |
| `api tests on local stack` | Checks out `crumbcompass-backend` (`main`), seeds SQLite, starts the API and runs `pytest tests/api -m "not auth"`. |
| `auth and ui tests on local stack` | Starts a throwaway Supabase (database, auth, gateway, Mailpit mail catcher) in Docker with the Supabase CLI, points the SQLite backend's auth at it, creates `testuser` and `testadmin` through the API, then runs `pytest tests/api -m auth` and the Playwright specs (Chromium) against `crumbcompass-web` (`main`) on the Vite dev server. No Supabase project or secret: the local stack makes its own keys. |

### Auth and UI tests on your machine, without a Supabase project

Needs Docker. The same steps as the `auth and ui tests on local stack` job:

```bash
mkdir -p /tmp/supabase && cd /tmp/supabase
npx supabase@3.7.0 init --yes
npx supabase@3.7.0 start -x realtime,storage-api,imgproxy,postgrest,postgres-meta,studio,edge-runtime,logflare,vector,supavisor
npx supabase@3.7.0 status    # prints the local URL, publishable and secret keys
```

Start the backend with `DATABASE_URL=sqlite:///./local.db RATE_LIMIT_ENABLED=false` plus `SUPABASE_URL`, `SUPABASE_KEY` (publishable) and `SUPABASE_SECRET_KEY` (secret) from that output, register `e2e-user@example.com` and `e2e-admin@example.com` (`POST /api/v1/auth/register`), set `is_admin = 1` for the admin in `local.db`, start the web (`npm run dev`), then `pytest tests/api -m auth` and `npx playwright test --project=chromium`. `npx supabase@3.7.0 stop` removes it all. With a Chromium that is already installed, set `PW_CHROMIUM_PATH` to its executable instead of `npx playwright install`.

## Writing New Tests

### API Test Example

```python
# tests/api/test_bakeries.py
import pytest
from httpx import AsyncClient

async def test_create_bakery_requires_auth(api_client: AsyncClient):
    """Test that creating a bakery requires authentication"""
    response = await api_client.post("/api/v1/bakeries", json={
        "name": "Test Bakery",
        "address": "123 Test St"
    })
    assert response.status_code == 401

async def test_create_bakery_as_admin(
    api_client: AsyncClient,
    admin_token: str
):
    """Test bakery creation as admin user"""
    response = await api_client.post(
        "/api/v1/bakeries",
        json={"name": "Test Bakery", "address": "123 Test St"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Bakery"
```

### UI Test Example

```javascript
// tests/ui/bakeries.spec.js
import { test, expect } from '@playwright/test';

test('user can browse bakeries without login', async ({ page }) => {
  await page.goto('http://localhost:5173/bakeries');

  // Wait for bakeries to load
  await expect(page.locator('.bakery-card')).toHaveCountGreaterThan(0);

  // Click first bakery
  await page.locator('.bakery-card').first().click();

  // Verify detail page loads
  await expect(page).toHaveURL(/\/bakeries\/\d+/);
  await expect(page.locator('h1')).toBeVisible();
});
```

## Troubleshooting

### Backend Not Starting

```bash
# Check if port 8000 is already in use
lsof -i:8000

# Kill existing process
lsof -ti:8000 | xargs kill -9

# Start backend manually
cd ../crumbcompass-backend
source venv/bin/activate
RATE_LIMIT_ENABLED=false uvicorn app.main:app --reload --port 8000
```

### Frontend Not Starting

```bash
# Check if port 5173 is in use
lsof -i:5173

# Kill existing process
lsof -ti:5173 | xargs kill -9

# Start frontend manually
cd ../crumbcompass-web
npm run dev
```

### Database Connection Errors

```bash
# Verify Supabase connection
psql $DATABASE_URL -c "SELECT 1"

# Check .env file has correct credentials
cat .env | grep DATABASE_URL
```

### Test Failures

```bash
# Run single test with verbose output
pytest tests/api/test_auth.py::test_user_registration -vv

# Run with debugging
pytest tests/api/test_auth.py --pdb

# Check test logs
tail -f logs/test.log
```

## Best Practices

1. **Isolation**: Each test should be independent and not rely on other tests
2. **Cleanup**: Tests should clean up resources (users, bakeries, etc.) after completion
3. **Realistic Data**: Use realistic test data that mirrors production scenarios
4. **Assertions**: Each test should have clear, specific assertions
5. **Documentation**: Complex tests should include docstrings explaining purpose
6. **Performance**: Keep tests fast - use mocks where appropriate

## Contributing

When adding new features to backend/frontend, also add corresponding tests here:

1. Create new test file in appropriate directory (`api/`, `ui/`, or `performance/`)
2. Write tests covering happy path and error cases
3. Run tests locally: `pytest tests/api/your_test.py -v`
4. Commit and push - CI will run full test suite

## License

MIT License - See [LICENSE](LICENSE) file

## Links

- [Backend Repository](https://github.com/MortenBeck/crumbcompass-backend)
- [Frontend Repository](https://github.com/CrumbCompass/crumbcompass-web)
- [iOS Repository](https://github.com/CrumbCompass/crumbcompass-ios) (future)
- [Android Repository](https://github.com/CrumbCompass/crumbcompass-android) (future)
- [Phase 5 Testing Plan](../PHASE_5_INTEGRATION_TESTING.md)

---

**Last Updated**: 2025-12-25
**Status**: Phase 5 - Integration Testing in Progress
