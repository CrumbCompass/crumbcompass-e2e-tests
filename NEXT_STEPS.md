# Next Steps: Running the Tests

## Prerequisites Complete ✅

The testing infrastructure is ready to use. To execute tests:

## 1. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit with your Supabase credentials
nano .env
```

Required variables:
- `SUPABASE_URL` - From Supabase dashboard
- `SUPABASE_PUBLISHABLE_KEY` - From Supabase dashboard (Settings → API Keys, `sb_publishable_...`)
- `DATABASE_URL` - PostgreSQL connection string

## 2. Install Dependencies

```bash
# Python dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Node dependencies
npm install
npx playwright install
```

## 3. Start Services

**Backend** (Terminal 1):
```bash
cd ../crumbcompass-backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Frontend** (Terminal 2):
```bash
cd ../crumbcompass-web
npm run dev
```

## 4. Run Tests

```bash
# Run everything
./scripts/run-all-tests.sh

# Or run specific suites
pytest tests/api/ -v              # API tests only
npm run test:ui                   # UI tests only
pytest -m smoke -v                # Quick smoke tests
```

## 5. View Results

```bash
# Coverage report
open reports/coverage/index.html

# Playwright report
npx playwright show-report
```

---

**See**: [QUICKSTART.md](QUICKSTART.md) for detailed instructions
