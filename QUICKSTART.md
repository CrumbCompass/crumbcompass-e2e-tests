# CrumbCompass E2E Tests - Quick Start Guide

Get up and running with integration testing in 5 minutes!

## Prerequisites

- Python 3.11+
- Node.js 18+
- Backend and Frontend repositories cloned locally
- Supabase project configured

## Step 1: Clone and Configure

```bash
# Clone this repository
git clone https://github.com/CrumbCompass/crumbcompass-e2e-tests.git
cd crumbcompass-e2e-tests

# Copy environment template
cp .env.example .env

# Edit .env with your configuration
nano .env  # or use your favorite editor
```

**Important**: Set these values in `.env`:
- `BACKEND_URL` and `BACKEND_API_URL`
- `FRONTEND_URL`
- `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`
- `DATABASE_URL`

## Step 2: Install Dependencies

```bash
# Install Python dependencies
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Install Node dependencies
npm install

# Install Playwright browsers (one-time setup)
npx playwright install
```

## Step 3: Start Services

You need both backend and frontend running:

**Terminal 1 - Backend:**
```bash
cd ../crumbcompass-backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd ../crumbcompass-web
npm run dev
```

Verify services are running:
- Backend API: http://localhost:8000/docs
- Frontend: http://localhost:5173

## Step 4: Run Tests

**Option A: Run everything (recommended first time)**
```bash
./scripts/run-all-tests.sh
```

**Option B: Run specific test suites**

```bash
# API tests only
pytest tests/api/ -v

# UI tests only
npm run test:ui

# Specific test file
pytest tests/api/test_auth.py -v

# With coverage report
pytest --cov=tests --cov-report=html
```

**Option C: Run tests in parallel (faster)**
```bash
pytest -n auto  # Uses all CPU cores
```

## Step 5: View Results

After tests complete:

```bash
# View API test coverage
open reports/coverage/index.html  # macOS
xdg-open reports/coverage/index.html  # Linux
start reports/coverage/index.html  # Windows

# View Playwright UI test results
npx playwright show-report
```

## Common Testing Workflows

### 🔍 Quick Smoke Test (fastest)

```bash
# Run only critical smoke tests
pytest -m smoke -v
```

### 🧪 Test a Specific Feature

```bash
# Test authentication only
pytest -m auth -v

# Test bakery operations only
pytest -m bakery -v
```

### 🐛 Debug a Failing Test

```bash
# Run single test with full output
pytest tests/api/test_auth.py::test_user_registration_success -vv

# Drop into debugger on failure
pytest --pdb

# Run UI tests in headed mode (see browser)
npm run test:ui:headed
```

### ⚡ Performance Testing

```bash
# Run performance benchmarks
pytest -m performance -v

# Generate performance report
pytest --benchmark-only --benchmark-autosave
```

## Troubleshooting

### Backend Not Running

```bash
# Check if port 8000 is in use
lsof -i:8000

# Kill existing process
lsof -ti:8000 | xargs kill -9
```

### Frontend Not Running

```bash
# Check if port 5173 is in use
lsof -i:5173

# Kill existing process
lsof -ti:5173 | xargs kill -9
```

### Database Connection Errors

```bash
# Test database connection
psql $DATABASE_URL -c "SELECT 1"

# Verify environment variables
cat .env | grep -E "DATABASE|SUPABASE"
```

### Test Failures

1. Check that both backend and frontend are running
2. Verify `.env` file has correct URLs
3. Check test logs in `reports/logs/test.log`
4. Run with verbose output: `pytest -vv`

## What Gets Tested?

### ✅ API Integration Tests (`tests/api/`)
- Authentication (register, login, logout, tokens)
- Bakery CRUD operations
- Review creation and management
- Product operations
- Search and filtering
- Pagination
- Authorization (admin vs regular users)
- Performance benchmarks

### ✅ UI End-to-End Tests (`tests/ui/`)
- User registration flow
- Login/logout flows
- Bakery browsing
- Review creation
- Protected routes
- Session persistence

### ✅ Performance Tests (`tests/performance/`)
- Response time benchmarks
- Load testing
- Cache effectiveness
- Database query optimization

## Next Steps

1. **Review test results** in the reports directory
2. **Add new tests** for features you're developing
3. **Run tests in CI/CD** (see `.github/workflows/test.yml`)
4. **Write custom tests** following examples in `tests/api/test_auth.py`

## Need Help?

- 📖 Full docs: [README.md](README.md)
- 🐛 Report issues: [GitHub Issues](https://github.com/CrumbCompass/crumbcompass-e2e-tests/issues)
- 📋 Testing plan: [../PHASE_5_INTEGRATION_TESTING.md](../PHASE_5_INTEGRATION_TESTING.md)

---

**Pro Tip**: Add this alias to your shell profile for quick testing:

```bash
alias cctest="cd /path/to/crumbcompass-e2e-tests && ./scripts/run-all-tests.sh"
```

Then just run: `cctest`
