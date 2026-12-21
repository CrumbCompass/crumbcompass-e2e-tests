"""
Pytest configuration and shared fixtures for CrumbCompass E2E tests

This file contains fixtures that are automatically available to all test files.
"""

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
    """Get the Supabase publishable key (sb_publishable_...) from environment."""
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY")
    if not key:
        pytest.skip("SUPABASE_PUBLISHABLE_KEY not configured")
    return key


# ============================================
# HTTP Client Fixtures
# ============================================

@pytest.fixture
async def api_client(backend_url: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """
    Async HTTP client for API testing (function-scoped, fresh per test)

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
    backend_url: str,
    test_user_token: str
) -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client with authentication headers for test user"""
    async with httpx.AsyncClient(
        base_url=backend_url,
        timeout=30.0,
        follow_redirects=True,
        headers={"Authorization": f"Bearer {test_user_token}"}
    ) as client:
        yield client


@pytest.fixture
async def admin_client(
    backend_url: str,
    admin_user_token: str
) -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client with authentication headers for admin user"""
    async with httpx.AsyncClient(
        base_url=backend_url,
        timeout=30.0,
        follow_redirects=True,
        headers={"Authorization": f"Bearer {admin_user_token}"}
    ) as client:
        yield client


# ============================================
# Authentication Fixtures
# ============================================

def _required_env(name: str) -> str:
    """Test passwords are never stored in this public repo: set them in the environment."""
    value = os.getenv(name)
    if not value:
        pytest.fail(f"{name} is not set. Put a password of your own in your local .env (see .env.example).")
    return value


@pytest.fixture(scope="session")
def test_user_credentials() -> dict:
    """Test user credentials from environment"""
    return {
        "email": os.getenv("TEST_USER_EMAIL", "e2e-user@example.com"),
        "password": _required_env("TEST_USER_PASSWORD"),
        "username": os.getenv("TEST_USER_USERNAME", "testuser")
    }


@pytest.fixture(scope="session")
def admin_user_credentials() -> dict:
    """Admin user credentials from environment"""
    return {
        "email": os.getenv("TEST_ADMIN_EMAIL", "e2e-admin@example.com"),
        "password": _required_env("TEST_ADMIN_PASSWORD"),
        "username": os.getenv("TEST_ADMIN_USERNAME", "testadmin")
    }


@pytest.fixture
async def test_user_token(
    backend_url: str,
    test_user_credentials: dict
) -> str:
    """
    Get JWT token for test user (creates user if doesn't exist).
    Function-scoped to avoid cross-loop issues with Python 3.14.
    """
    async with httpx.AsyncClient(base_url=backend_url, timeout=30.0) as client:
        # Try to login first
        login_response = await client.post("/auth/login", json={
            "email": test_user_credentials["email"],
            "password": test_user_credentials["password"]
        })

        if login_response.status_code == 200:
            return login_response.json()["access_token"]

        # User doesn't exist or mismatched state, try to create it
        register_response = await client.post("/auth/register", json={
            "email": test_user_credentials["email"],
            "password": test_user_credentials["password"],
            "username": test_user_credentials["username"]
        })

        if register_response.status_code == 503:
            # Backend without Supabase (the SQLite stack in CI): auth can't work there.
            pytest.skip(f"Backend auth unavailable: {register_response.text}")

        if register_response.status_code in [200, 201, 409]:
            # 409 = already exists in Supabase, login should still work
            login_response = await client.post("/auth/login", json={
                "email": test_user_credentials["email"],
                "password": test_user_credentials["password"]
            })
            if login_response.status_code == 200:
                return login_response.json()["access_token"]

    pytest.fail(f"Failed to create/login test user: {register_response.text}")


@pytest.fixture
async def admin_user_token(
    backend_url: str,
    admin_user_credentials: dict
) -> str:
    """
    Get JWT token for admin user.
    Note: Admin users must be created manually in Supabase.
    """
    async with httpx.AsyncClient(base_url=backend_url, timeout=30.0) as client:
        login_response = await client.post("/auth/login", json={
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
    """Sample data for creating a bakery (matches BakeryCreate schema)"""
    return {
        "name": "Test Bakery E2E",
        "zipCode": "1000",
        "streetName": "Test Street",
        "streetNumber": "123",
        "websiteUrl": "https://test-bakery.example.com",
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
async def cleanup_test_data():
    """
    Automatically clean up test data after each test.
    """
    yield
    # Add cleanup logic here if needed
    pass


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
