# Docker Guide - CrumbCompass E2E Tests

Complete Docker setup for running integration and end-to-end tests.

## Quick Start

```bash
# Configure environment
cp .env.example .env
# Edit .env with your Supabase credentials

# Build test image
docker-compose build

# Run all tests (requires backend and frontend running)
docker-compose up

# Run specific test suite
docker-compose run e2e-tests pytest tests/api/ -v
docker-compose run e2e-tests npm run test:ui
```

## Prerequisites

Before running tests, ensure backend and frontend are running:

```bash
# Terminal 1: Backend
cd ../crumbcompass-backend
docker-compose up

# Terminal 2: Frontend
cd ../crumbcompass-web
docker-compose up

# Terminal 3: E2E Tests
cd ../crumbcompass-e2e-tests
docker-compose up
```

## Files Overview

- `Dockerfile` - Test runner image (Python + Node + Playwright)
- `docker-compose.yml` - Test orchestration
- `.env.example` - Environment template

## Test Image

The test image includes:
- ✅ Python 3.11 with pytest
- ✅ Node.js 18 with Playwright
- ✅ Playwright browsers (Chromium, Firefox, WebKit)
- ✅ All test dependencies

**Base Image**: mcr.microsoft.com/playwright:v1.49.1-focal

## Running Tests

### All Tests

```bash
# Run complete test suite
docker-compose up

# View results
ls reports/
```

### Specific Test Suites

```bash
# API tests only
docker-compose run e2e-tests pytest tests/api/ -v

# UI tests only
docker-compose run e2e-tests npm run test:ui

# Smoke tests (fast)
docker-compose run e2e-tests pytest -m smoke -v

# Performance tests
docker-compose run e2e-tests pytest -m performance -v
```

### Interactive Testing

```bash
# Open shell in test container
docker-compose run e2e-tests /bin/bash

# Then run tests manually
pytest tests/api/test_auth.py -vv
npm run test:ui:headed  # Won't work in container (no display)
```

## Environment Variables

Required in `.env`:

```bash
# Backend Configuration
BACKEND_URL=http://backend:8000
BACKEND_API_URL=http://backend:8000/api/v1

# Frontend Configuration
FRONTEND_URL=http://frontend:5173

# Supabase (for test user creation)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# Test Database (separate from production!)
DATABASE_URL=postgresql://...

# Test User Credentials
TEST_USER_EMAIL=e2e-user@example.com
TEST_USER_PASSWORD=REDACTED-test-password
TEST_ADMIN_EMAIL=e2e-admin@example.com
TEST_ADMIN_PASSWORD=REDACTED-test-password
```

## Networking

### Service Discovery

Tests connect to backend and frontend using Docker service names:

```python
# In tests
BACKEND_URL = "http://backend:8000"  # Not localhost!
FRONTEND_URL = "http://frontend:5173"
```

### Shared Network

All services must be on `crumbcompass-network`:

```bash
# Create network (if doesn't exist)
docker network create crumbcompass-network

# Verify services are connected
docker network inspect crumbcompass-network
```

## Test Reports

### Report Locations

Tests generate reports in `./reports/`:

```
reports/
├── api/           # Pytest results
├── ui/            # Playwright results
├── performance/   # Performance benchmarks
├── logs/          # Test logs
└── coverage/      # Code coverage HTML
```

### Viewing Reports

```bash
# API coverage report
open reports/coverage/index.html

# Playwright UI report
npx playwright show-report reports/ui

# Check test logs
tail -f reports/logs/test.log
```

## Common Test Scenarios

### Test New API Endpoint

```bash
# 1. Start services
cd ../crumbcompass-backend && docker-compose up -d
cd ../crumbcompass-frontend && docker-compose up -d

# 2. Run API tests
cd ../crumbcompass-e2e-tests
docker-compose run e2e-tests pytest tests/api/ -v

# 3. Check results
cat reports/logs/test.log
```

### Test UI Flow

```bash
# Run headless UI tests
docker-compose run e2e-tests npm run test:ui

# View report
npx playwright show-report reports/ui
```

### Performance Benchmarking

```bash
# Run performance tests
docker-compose run e2e-tests pytest -m performance -v

# Check results
cat reports/performance/benchmark.json
```

## Troubleshooting

### Services Not Found

```bash
# Error: "Failed to establish connection to http://backend:8000"

# Check backend is running
docker ps | grep crumbcompass-backend

# Check network connection
docker network inspect crumbcompass-network

# Restart backend
cd ../crumbcompass-backend
docker-compose restart
```

### Database Connection Errors

```bash
# Verify DATABASE_URL in .env
cat .env | grep DATABASE_URL

# Test connection from container
docker-compose run e2e-tests \
  python3 -c "from sqlalchemy import create_engine; import os; engine = create_engine(os.getenv('DATABASE_URL')); print(engine.connect())"
```

### Playwright Browser Errors

```bash
# Browsers already included in base image
# But if needed, reinstall:
docker-compose run e2e-tests npx playwright install --with-deps

# Check browser installation
docker-compose run e2e-tests npx playwright --version
```

### Tests Timeout

```bash
# Increase service startup timeout
# Edit docker-compose.yml:
environment:
  SERVICE_STARTUP_TIMEOUT: 120  # Increase from 60

# Or wait manually before running tests
sleep 30 && docker-compose up
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: E2E Tests

on: [push, pull_request]

jobs:
  e2e-tests:
    runs-on: ubuntu-latest

    services:
      backend:
        image: ghcr.io/crumbcompass/backend:latest
        env:
          DATABASE_URL: ${{ secrets.TEST_DATABASE_URL }}
          SUPABASE_URL: ${{ secrets.SUPABASE_URL }}
          SUPABASE_KEY: ${{ secrets.SUPABASE_KEY }}
        ports:
          - 8000:8000

      frontend:
        image: ghcr.io/crumbcompass/frontend:latest
        ports:
          - 5173:5173

    steps:
      - uses: actions/checkout@v3

      - name: Run E2E Tests
        run: |
          cd crumbcompass-e2e-tests
          docker-compose run \
            -e BACKEND_URL=http://backend:8000 \
            -e FRONTEND_URL=http://frontend:5173 \
            e2e-tests

      - name: Upload Test Reports
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: test-reports
          path: reports/
```

## Performance Optimization

### Faster Test Execution

```bash
# Run tests in parallel
docker-compose run e2e-tests pytest -n auto

# Run only changed tests (with pytest-testmon)
docker-compose run e2e-tests pytest --testmon

# Use smaller test subset for quick feedback
docker-compose run e2e-tests pytest -m smoke -v
```

### Cache Test Dependencies

The Dockerfile already caches:
- ✅ Python packages (pytest, httpx, etc.)
- ✅ Node packages (Playwright, etc.)
- ✅ Playwright browsers

Rebuild only when dependencies change.

## Best Practices

### Test Isolation

- ✅ Each test run uses fresh database state
- ✅ Test users created automatically
- ✅ Cleanup after each test

### Environment Separation

```bash
# NEVER run tests against production database!
# Use separate Supabase project or database

# Good: test database
DATABASE_URL=postgresql://...test-db...

# Bad: production database
DATABASE_URL=postgresql://...prod-db...  # DON'T DO THIS!
```

### Debugging Failed Tests

```bash
# Run single test with verbose output
docker-compose run e2e-tests \
  pytest tests/api/test_auth.py::test_user_registration -vv

# Check test logs
tail -f reports/logs/test.log

# Run with debugger
docker-compose run e2e-tests \
  pytest tests/api/test_auth.py --pdb
```

## Cleanup

```bash
# Remove test containers
docker-compose down

# Remove test containers and volumes
docker-compose down -v

# Clean up reports
rm -rf reports/*
```

## Support

- **Documentation**: [README.md](README.md)
- **Quick Start**: [QUICKSTART.md](QUICKSTART.md)
- **Test Plan**: [../PHASE_5_INTEGRATION_TESTING.md](../PHASE_5_INTEGRATION_TESTING.md)

---

**Last Updated**: 2025-12-25
**Python Version**: 3.11
**Node Version**: 18
**Playwright Version**: 1.49.1
