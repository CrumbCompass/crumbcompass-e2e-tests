#!/bin/bash

# CrumbCompass E2E Tests - Run All Tests
# This script runs the complete test suite: API + UI + Performance

set -e  # Exit on error

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  CrumbCompass E2E Test Suite Runner   ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Change to project root
cd "$PROJECT_ROOT"

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ Error: .env file not found${NC}"
    echo "   Copy .env.example to .env and configure it"
    exit 1
fi

# Load environment variables
source .env 2>/dev/null || true

# ============================================
# Check Prerequisites
# ============================================

echo -e "${YELLOW}📋 Checking Prerequisites...${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Python: $(python3 --version)${NC}"

# Check Node
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js not found${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Node.js: $(node --version)${NC}"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⚙️  Creating Python virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Check if dependencies are installed
if ! python3 -c "import pytest" &> /dev/null; then
    echo -e "${YELLOW}⚙️  Installing Python dependencies...${NC}"
    pip install -q --upgrade pip
    pip install -q -r requirements.txt
fi

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}⚙️  Installing Node dependencies...${NC}"
    npm install --silent
fi

# Check if Playwright browsers are installed
if [ ! -d "$HOME/.cache/ms-playwright" ] && [ ! -d "$HOME/Library/Caches/ms-playwright" ]; then
    echo -e "${YELLOW}⚙️  Installing Playwright browsers...${NC}"
    npx playwright install
fi

echo ""

# ============================================
# Check Services
# ============================================

echo -e "${YELLOW}🔌 Checking Services...${NC}"

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:5173}"

# Check backend
if curl -s -f -o /dev/null "$BACKEND_URL/api/v1/docs"; then
    echo -e "${GREEN}✅ Backend API is running at $BACKEND_URL${NC}"
else
    echo -e "${RED}❌ Backend API is NOT running at $BACKEND_URL${NC}"
    echo "   Start it with: cd ../crumbcompass-backend && uvicorn app.main:app --reload"
    exit 1
fi

# Check frontend
if curl -s -f -o /dev/null "$FRONTEND_URL"; then
    echo -e "${GREEN}✅ Frontend is running at $FRONTEND_URL${NC}"
else
    echo -e "${YELLOW}⚠️  Frontend is NOT running at $FRONTEND_URL${NC}"
    echo "   UI tests will be skipped. Start with: cd ../crumbcompass-web && npm run dev"
    SKIP_UI_TESTS=true
fi

echo ""

# ============================================
# Run Tests
# ============================================

TEST_FAILED=0

# Parse command-line arguments
RUN_API_TESTS=true
RUN_UI_TESTS=true
RUN_PERF_TESTS=false
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --api-only)
            RUN_UI_TESTS=false
            RUN_PERF_TESTS=false
            shift
            ;;
        --ui-only)
            RUN_API_TESTS=false
            RUN_PERF_TESTS=false
            shift
            ;;
        --with-performance)
            RUN_PERF_TESTS=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--api-only] [--ui-only] [--with-performance] [-v|--verbose]"
            exit 1
            ;;
    esac
done

# API Tests
if [ "$RUN_API_TESTS" = true ]; then
    echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║        Running API Tests (pytest)     ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
    echo ""

    if [ "$VERBOSE" = true ]; then
        pytest tests/api/ -v --cov=tests --cov-report=term-missing || TEST_FAILED=1
    else
        pytest tests/api/ -v || TEST_FAILED=1
    fi

    echo ""
fi

# UI Tests
if [ "$RUN_UI_TESTS" = true ] && [ "$SKIP_UI_TESTS" != true ]; then
    echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║      Running UI Tests (Playwright)    ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
    echo ""

    if [ "$VERBOSE" = true ]; then
        npm run test:ui || TEST_FAILED=1
    else
        npm run test:ui 2>&1 | grep -E "PASS|FAIL|✓|✗" || TEST_FAILED=1
    fi

    echo ""
fi

# Performance Tests
if [ "$RUN_PERF_TESTS" = true ]; then
    echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║    Running Performance Tests          ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
    echo ""

    pytest tests/performance/ -v || TEST_FAILED=1

    echo ""
fi

# ============================================
# Summary
# ============================================

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           Test Suite Summary           ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

if [ $TEST_FAILED -eq 0 ]; then
    echo -e "${GREEN}✅ All tests passed!${NC}"
    echo ""
    echo "📊 View detailed reports:"
    echo "   - API Coverage:    reports/coverage/index.html"
    echo "   - UI Results:      npx playwright show-report"
    echo ""
    exit 0
else
    echo -e "${RED}❌ Some tests failed${NC}"
    echo ""
    echo "📊 Check reports for details:"
    echo "   - API Results:     reports/api/"
    echo "   - UI Results:      npx playwright show-report"
    echo ""
    exit 1
fi
