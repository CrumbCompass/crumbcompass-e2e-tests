"""
Pytest configuration and shared fixtures for CrumbCompass E2E tests

This file contains fixtures that are automatically available to all test files.
"""

import asyncio
import os
from typing import AsyncGenerator, Generator

import httpx
import pytest
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# ============================================
# Pytest Configuration
# ============================================

def pytest_configure(config):
    """Configure pytest with custom settings"""
    # Add custom markers
    config.addinivalue_line("markers", "api: mark test as API integration test")
    config.addinivalue_line("markers", "ui: mark test as UI end-to-end test")
    config.addinivalue_line("markers", "performance: mark test as performance test")
    config.addinivalue_line("markers", "smoke: mark test as smoke test")


# ============================================
# Environment Configuration Fixtures
# ============================================

@pytest.fixture(scope="session")
def backend_url() -> str:
    """Get backend API base URL from environment"""
    url = os.getenv("BACKEND_API_URL", "http://localhost:8000/api/v1")
    return url


@pytest.fixture(scope="session")
def frontend_url() -> str:
    """Get frontend URL from environment"""
    url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    return url


@pytest.fixture(scope="session")
def supabase_url() -> str:
    """Get Supabase URL from environment"""
    url = os.getenv("SUPABASE_URL")
    if not url:
        pytest.skip("SUPABASE_URL not configured")
    return url


@pytest.fixture(scope="session")
def supabase_key() -> str:
    """Get Supabase anon key from environment"""
    key = os.getenv("SUPABASE_ANON_KEY")
    if not key:
        pytest.skip("SUPABASE_ANON_KEY not configured")
    return key


# ============================================
# HTTP Client Fixtures
# ============================================

@pytest.fixture(scope="session")
async def api_client(backend_url: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """
    Async HTTP client for API testing

    Usage:
        async def test_something(api_client):
            response = await api_client.get("/bakeries")
            assert response.status_code == 200
    """
    async with httpx.AsyncClient(
        base_url=backend_url,
        timeout=30.0,
        follow_redirects=True
    ) as client:
        yield client


@pytest.fixture
async def authenticated_client(
    api_client: httpx.AsyncClient,
    test_user_token: str
) -> httpx.AsyncClient:
    """HTTP client with authentication headers for test user"""
    api_client.headers.update({
        "Authorization": f"Bearer {test_user_token}"
    })
    return api_client


@pytest.fixture
async def admin_client(
    api_client: httpx.AsyncClient,
    admin_user_token: str
) -> httpx.AsyncClient:
    """HTTP client with authentication headers for admin user"""
    api_client.headers.update({
        "Authorization": f"Bearer {admin_user_token}"
    })
    return api_client


# ============================================
# Authentication Fixtures
# ============================================

@pytest.fixture(scope="session")
def test_user_credentials() -> dict:
    """Test user credentials from environment"""
    return {
        "email": os.getenv("TEST_USER_EMAIL", "e2e-user@example.com"),
        "password": os.getenv("TEST_USER_PASSWORD", "REDACTED-test-password"),
        "username": os.getenv("TEST_USER_USERNAME", "testuser")
    }


@pytest.fixture(scope="session")
def admin_user_credentials() -> dict:
    """Admin user credentials from environment"""
    return {
        "email": os.getenv("TEST_ADMIN_EMAIL", "e2e-admin@example.com"),
        "password": os.getenv("TEST_ADMIN_PASSWORD", "REDACTED-test-password"),
        "username": os.getenv("TEST_ADMIN_USERNAME", "testadmin")
    }


@pytest.fixture(scope="session")
async def test_user_token(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict
) -> str:
    """
    Get JWT token for test user (creates user if doesn't exist)

    This fixture:
    1. Tries to login with test user credentials
    2. If login fails (404), creates the user
    3. Returns the JWT access token
    """
    # Try to login first
    login_response = await api_client.post("/auth/login", json={
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    })

    if login_response.status_code == 200:
        return login_response.json()["access_token"]

    # User doesn't exist, create it
    register_response = await api_client.post("/auth/register", json={
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"],
        "username": test_user_credentials["username"]
    })

    if register_response.status_code in [200, 201]:
        # Login to get token
        login_response = await api_client.post("/auth/login", json={
            "email": test_user_credentials["email"],
            "password": test_user_credentials["password"]
        })
        return login_response.json()["access_token"]

    pytest.fail(f"Failed to create test user: {register_response.text}")


@pytest.fixture(scope="session")
async def admin_user_token(
    api_client: httpx.AsyncClient,
    admin_user_credentials: dict
) -> str:
    """
    Get JWT token for admin user

    Note: Admin users typically must be created manually in Supabase
    or through a database script, not via API registration.
    """
    login_response = await api_client.post("/auth/login", json={
        "email": admin_user_credentials["email"],
        "password": admin_user_credentials["password"]
    })

    if login_response.status_code == 200:
        return login_response.json()["access_token"]

    pytest.skip(f"Admin user not found. Create manually in Supabase: {admin_user_credentials['email']}")


# ============================================
# Test Data Fixtures
# ============================================

@pytest.fixture
def sample_bakery_data() -> dict:
    """Sample data for creating a bakery"""
    return {
        "name": "Test Bakery E2E",
        "address": "123 Test Street, Copenhagen",
        "city": "Copenhagen",
        "postal_code": "1000",
        "phone": "+4512345678",
        "website": "https://test-bakery.example.com",
        "description": "A test bakery created during E2E testing",
        "opening_hours": "Mon-Fri: 7:00-18:00, Sat: 8:00-16:00",
    }


@pytest.fixture
def sample_review_data() -> dict:
    """Sample data for creating a review"""
    return {
        "rating": 4.5,
        "comment": "Great bakery! The pastries are delicious.",
        "title": "Excellent pastries"
    }


@pytest.fixture
def sample_product_data() -> dict:
    """Sample data for creating a product"""
    return {
        "name": "Test Croissant",
        "description": "A delicious test croissant",
        "price": 25.00,
        "category_id": 1  # Assuming category 1 exists
    }


# ============================================
# Cleanup Fixtures
# ============================================

@pytest.fixture(autouse=True)
async def cleanup_test_data(api_client: httpx.AsyncClient):
    """
    Automatically clean up test data after each test

    This fixture runs before and after each test.
    Use it to ensure tests don't leave orphaned data.
    """
    # Setup (runs before test)
    yield

    # Teardown (runs after test)
    # Add cleanup logic here if needed
    # For example: delete test bakeries, reviews, etc.
    pass


# ============================================
# Event Loop Configuration (for async tests)
# ============================================

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================
# Utility Fixtures
# ============================================

@pytest.fixture
def assert_response_time():
    """
    Helper to assert response time is within acceptable limits

    Usage:
        response = await api_client.get("/bakeries")
        assert_response_time(response, max_ms=200)
    """
    def _assert(response: httpx.Response, max_ms: int):
        elapsed_ms = response.elapsed.total_seconds() * 1000
        assert elapsed_ms < max_ms, f"Response took {elapsed_ms:.2f}ms, expected < {max_ms}ms"

    return _assert


@pytest.fixture
def assert_valid_pagination():
    """
    Helper to assert pagination response structure

    Usage:
        response = await api_client.get("/bakeries?page=1&limit=20")
        assert_valid_pagination(response.json())
    """
    def _assert(data: dict):
        assert "items" in data, "Missing 'items' in paginated response"
        assert "total" in data, "Missing 'total' in paginated response"
        assert "page" in data, "Missing 'page' in paginated response"
        assert "pages" in data, "Missing 'pages' in paginated response"
        assert isinstance(data["items"], list), "'items' should be a list"

    return _assert
