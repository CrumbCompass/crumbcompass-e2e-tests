# E2E Tests Dockerfile for CrumbCompass
# Includes both Python (pytest) and Node (Playwright) for complete testing

FROM mcr.microsoft.com/playwright:v1.49.1-focal

# Install Python
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    python3-venv \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Install Node dependencies
COPY package.json package-lock.json ./
RUN npm ci

# Playwright browsers are already installed in the base image
# But we can ensure they're updated
RUN npx playwright install --with-deps

# Copy test files
COPY tests ./tests
COPY utils ./utils
COPY pytest.ini ./
COPY playwright.config.js ./

# Create reports directory
RUN mkdir -p reports/api reports/ui reports/performance reports/logs reports/coverage

# Health check (simple check that dependencies are installed)
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python3 -c "import pytest" && node -e "require('@playwright/test')" || exit 1

# Default command runs all tests
CMD ["./scripts/run-all-tests.sh"]
