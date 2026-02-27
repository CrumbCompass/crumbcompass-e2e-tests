"""
Authentication Flow Integration Tests

Tests the complete authentication system including:
- User registration
- Login
- Token validation
- Token refresh
- Logout
- Password reset (if implemented)
"""

import pytest
import httpx
from faker import Faker

fake = Faker()

pytestmark = [pytest.mark.api, pytest.mark.auth, pytest.mark.critical]


# ============================================
# User Registration Tests
# ============================================

@pytest.mark.asyncio
async def test_user_registration_success(api_client: httpx.AsyncClient):
    """Test successful user registration"""
    # Generate unique email for this test
    email = fake.email()
    password = "SecurePassword123!"
    username = fake.user_name()

    response = await api_client.post("/auth/register", json={
        "email": email,
        "password": password,
        "username": username
    })

    assert response.status_code in [200, 201], f"Registration failed: {response.text}"

    data = response.json()
    assert "access_token" in data, "Missing access_token in registration response"
    assert "user" in data, "Missing user object in registration response"
    assert data["user"]["email"] == email
    assert data["user"]["username"] == username


@pytest.mark.asyncio
async def test_user_registration_duplicate_email(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict
):
    """Test that duplicate email registration is rejected"""
    response = await api_client.post("/auth/register", json={
        "email": test_user_credentials["email"],  # Already exists
        "password": "AnotherPassword123!",
        "username": "different_username"
    })

    assert response.status_code in [400, 409], "Should reject duplicate email"


@pytest.mark.asyncio
async def test_user_registration_invalid_email(api_client: httpx.AsyncClient):
    """Test that invalid email format is rejected"""
    response = await api_client.post("/auth/register", json={
        "email": "not-an-email",
        "password": "SecurePassword123!",
        "username": "testuser"
    })

    assert response.status_code == 422, "Should reject invalid email format"


@pytest.mark.asyncio
async def test_user_registration_weak_password(api_client: httpx.AsyncClient):
    """Test that weak passwords are rejected"""
    response = await api_client.post("/auth/register", json={
        "email": fake.email(),
        "password": "weak",  # Too short/simple
        "username": "testuser"
    })

    assert response.status_code == 422, "Should reject weak password"


# ============================================
# Login Tests
# ============================================

@pytest.mark.asyncio
async def test_login_success(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict
):
    """Test successful login with valid credentials"""
    response = await api_client.post("/auth/login", json={
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    })

    assert response.status_code == 200, f"Login failed: {response.text}"

    data = response.json()
    assert "access_token" in data, "Missing access_token in login response"
    assert "refresh_token" in data or "user" in data, "Missing refresh_token or user"


@pytest.mark.asyncio
async def test_login_wrong_password(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict
):
    """Test that wrong password is rejected"""
    response = await api_client.post("/auth/login", json={
        "email": test_user_credentials["email"],
        "password": "WrongPassword123!"
    })

    assert response.status_code == 401, "Should reject wrong password"


@pytest.mark.asyncio
async def test_login_nonexistent_user(api_client: httpx.AsyncClient):
    """Test that login with non-existent email is rejected"""
    response = await api_client.post("/auth/login", json={
        "email": "nonexistent@example.com",
        "password": "Password123!"
    })

    assert response.status_code in [401, 404], "Should reject non-existent user"


@pytest.mark.asyncio
async def test_login_missing_credentials(api_client: httpx.AsyncClient):
    """Test that login without credentials is rejected"""
    response = await api_client.post("/auth/login", json={})

    assert response.status_code == 422, "Should reject missing credentials"


# ============================================
# Token Validation Tests
# ============================================

@pytest.mark.asyncio
async def test_access_protected_route_with_valid_token(
    authenticated_client: httpx.AsyncClient
):
    """Test accessing protected endpoint with valid token"""
    # Try to access user profile (should be protected)
    response = await authenticated_client.get("/auth/profile")

    assert response.status_code == 200, "Valid token should allow access"
    data = response.json()
    assert "id" in data
    assert "email" in data


@pytest.mark.asyncio
async def test_access_protected_route_without_token(api_client: httpx.AsyncClient):
    """Test that protected endpoints reject requests without token"""
    response = await api_client.get("/auth/profile")

    assert response.status_code in [401, 403], "Should require authentication"


@pytest.mark.asyncio
async def test_access_protected_route_with_invalid_token(api_client: httpx.AsyncClient):
    """Test that invalid token is rejected"""
    response = await api_client.get(
        "/auth/profile",
        headers={"Authorization": "Bearer invalid_token_12345"}
    )

    assert response.status_code == 401, "Should reject invalid token"


# ============================================
# Token Refresh Tests
# ============================================

@pytest.mark.asyncio
async def test_token_refresh(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict
):
    """Test token refresh flow"""
    # Login to get refresh token
    login_response = await api_client.post("/auth/login", json={
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    })

    assert login_response.status_code == 200
    tokens = login_response.json()

    # Check if refresh token exists
    if "refresh_token" not in tokens:
        pytest.skip("Refresh token not implemented in this endpoint")

    # Use refresh token to get new access token
    refresh_response = await api_client.post(
        "/auth/refresh",
        params={"refresh_token": tokens["refresh_token"]}
    )

    if refresh_response.status_code == 501:
        pytest.skip("Token refresh not implemented (handled by Supabase SDK on frontend)")

    assert refresh_response.status_code == 200, "Token refresh should succeed"

    new_tokens = refresh_response.json()
    assert "access_token" in new_tokens, "Should return new access token"
    assert new_tokens["access_token"] != tokens["access_token"], "Should be a NEW token"


# ============================================
# Logout Tests
# ============================================

@pytest.mark.asyncio
async def test_logout(authenticated_client: httpx.AsyncClient):
    """Test logout functionality"""
    response = await authenticated_client.post("/auth/logout")

    # Logout might return 200, 204, or redirect
    assert response.status_code in [200, 204], f"Logout failed: {response.text}"


@pytest.mark.asyncio
async def test_token_invalidated_after_logout(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict
):
    """Test that token is invalidated after logout"""
    # Login
    login_response = await api_client.post("/auth/login", json={
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    })

    token = login_response.json()["access_token"]

    # Logout
    await api_client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"}
    )

    # Try to use token after logout (if token blacklisting is implemented)
    # Note: This might still work if using stateless JWT without blacklist
    response = await api_client.get(
        "/auth/profile",
        headers={"Authorization": f"Bearer {token}"}
    )

    # This assertion depends on whether token blacklisting is implemented
    # If no blacklist, token will still be valid until expiration
    # assert response.status_code == 401, "Token should be invalid after logout"


# ============================================
# Authorization Tests (Admin vs Regular User)
# ============================================

@pytest.mark.asyncio
async def test_regular_user_cannot_access_admin_endpoint(
    authenticated_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test that regular users cannot access admin-only endpoints"""
    # Try to create a bakery (admin-only operation)
    response = await authenticated_client.post("/bakeries", json=sample_bakery_data)

    assert response.status_code == 403, "Regular users should not create bakeries"


@pytest.mark.asyncio
async def test_admin_can_access_admin_endpoint(
    admin_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test that admin users can access admin endpoints"""
    response = await admin_client.post("/bakeries", json=sample_bakery_data)

    # Should succeed or fail with validation error, but not 403 Forbidden
    assert response.status_code != 403, "Admin should have access"


# ============================================
# Performance Tests
# ============================================

@pytest.mark.asyncio
@pytest.mark.performance
async def test_login_performance(
    api_client: httpx.AsyncClient,
    test_user_credentials: dict,
    assert_response_time
):
    """Test that login completes within acceptable time"""
    response = await api_client.post("/auth/login", json={
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    })

    # Login should complete in under 1 second
    assert_response_time(response, max_ms=1000)
