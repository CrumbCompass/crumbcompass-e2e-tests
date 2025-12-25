"""
Bakery CRUD Operations Integration Tests

Tests all bakery-related endpoints:
- List bakeries (public)
- Get bakery details (public)
- Create bakery (admin only)
- Update bakery (admin only)
- Delete bakery (admin only)
- Search and filtering
"""

import pytest
import httpx
from faker import Faker

fake = Faker()

pytestmark = [pytest.mark.api, pytest.mark.bakery]


# ============================================
# Public Read Operations (No Auth Required)
# ============================================

@pytest.mark.asyncio
@pytest.mark.smoke
async def test_list_bakeries_public_access(
    api_client: httpx.AsyncClient,
    assert_valid_pagination
):
    """Test that anyone can list bakeries without authentication"""
    response = await api_client.get("/bakeries?page=1&limit=20")

    assert response.status_code == 200, f"Failed to list bakeries: {response.text}"

    data = response.json()
    assert_valid_pagination(data)


@pytest.mark.asyncio
async def test_list_bakeries_with_pagination(api_client: httpx.AsyncClient):
    """Test pagination parameters work correctly"""
    # Get page 1
    page1 = await api_client.get("/bakeries?page=1&limit=5")
    assert page1.status_code == 200

    data1 = page1.json()
    assert len(data1["items"]) <= 5, "Should respect limit parameter"

    # Get page 2 if available
    if data1["pages"] > 1:
        page2 = await api_client.get("/bakeries?page=2&limit=5")
        assert page2.status_code == 200

        data2 = page2.json()
        # Items on page 2 should be different from page 1
        page1_ids = [item["id"] for item in data1["items"]]
        page2_ids = [item["id"] for item in data2["items"]]
        assert not set(page1_ids).intersection(page2_ids), "Pages should have different items"


@pytest.mark.asyncio
async def test_get_bakery_details_public_access(api_client: httpx.AsyncClient):
    """Test that anyone can view bakery details without authentication"""
    # First, get a bakery ID from the list
    list_response = await api_client.get("/bakeries?page=1&limit=1")
    bakeries = list_response.json()["items"]

    if not bakeries:
        pytest.skip("No bakeries in database to test")

    bakery_id = bakeries[0]["id"]

    # Get details
    detail_response = await api_client.get(f"/bakeries/{bakery_id}")

    assert detail_response.status_code == 200, "Should be able to view bakery details"

    data = detail_response.json()
    assert data["id"] == bakery_id
    assert "name" in data
    assert "address" in data


@pytest.mark.asyncio
async def test_get_nonexistent_bakery(api_client: httpx.AsyncClient):
    """Test that requesting non-existent bakery returns 404"""
    response = await api_client.get("/bakeries/99999999")

    assert response.status_code == 404, "Should return 404 for non-existent bakery"


@pytest.mark.asyncio
@pytest.mark.performance
async def test_list_bakeries_performance(
    api_client: httpx.AsyncClient,
    assert_response_time
):
    """Test that bakeries list loads within acceptable time"""
    response = await api_client.get("/bakeries?page=1&limit=20")

    # Should complete in under 200ms
    assert_response_time(response, max_ms=200)


# ============================================
# Search and Filtering (Public)
# ============================================

@pytest.mark.asyncio
async def test_search_bakeries_by_name(api_client: httpx.AsyncClient):
    """Test searching bakeries by name"""
    # Get all bakeries first
    all_bakeries = await api_client.get("/bakeries?page=1&limit=100")
    if not all_bakeries.json()["items"]:
        pytest.skip("No bakeries to test search")

    # Get a bakery name to search for
    first_bakery = all_bakeries.json()["items"][0]
    search_term = first_bakery["name"][:5]  # Search by first few characters

    # Search
    search_response = await api_client.get(f"/bakeries?search={search_term}")

    assert search_response.status_code == 200
    results = search_response.json()["items"]

    # Should find at least the bakery we searched for
    assert len(results) > 0, "Search should return results"


@pytest.mark.asyncio
async def test_filter_bakeries_by_city(api_client: httpx.AsyncClient):
    """Test filtering bakeries by city"""
    response = await api_client.get("/bakeries?city=Copenhagen")

    assert response.status_code == 200
    data = response.json()

    # All results should be from Copenhagen (if city filter is implemented)
    for bakery in data["items"]:
        if "city" in bakery:
            assert "Copenhagen" in bakery.get("city", ""), "Filter not working correctly"


# ============================================
# Create Operations (Admin Only)
# ============================================

@pytest.mark.asyncio
async def test_create_bakery_requires_authentication(
    api_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test that creating a bakery requires authentication"""
    response = await api_client.post("/bakeries", json=sample_bakery_data)

    assert response.status_code == 401, "Should require authentication"


@pytest.mark.asyncio
async def test_create_bakery_requires_admin(
    authenticated_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test that regular users cannot create bakeries"""
    response = await authenticated_client.post("/bakeries", json=sample_bakery_data)

    assert response.status_code == 403, "Should require admin privileges"


@pytest.mark.asyncio
async def test_create_bakery_as_admin(
    admin_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test bakery creation as admin user"""
    response = await admin_client.post("/bakeries", json=sample_bakery_data)

    # Skip if admin user isn't configured
    if response.status_code == 401:
        pytest.skip("Admin user not configured")

    assert response.status_code in [200, 201], f"Failed to create bakery: {response.text}"

    data = response.json()
    assert data["name"] == sample_bakery_data["name"]
    assert data["address"] == sample_bakery_data["address"]
    assert "id" in data, "Created bakery should have an ID"

    # Cleanup - delete the created bakery
    bakery_id = data["id"]
    await admin_client.delete(f"/bakeries/{bakery_id}")


@pytest.mark.asyncio
async def test_create_bakery_validation(admin_client: httpx.AsyncClient):
    """Test that bakery creation validates required fields"""
    # Try to create bakery with missing required fields
    response = await admin_client.post("/bakeries", json={
        "name": "Incomplete Bakery"
        # Missing address and other required fields
    })

    # Skip if admin not configured
    if response.status_code == 401:
        pytest.skip("Admin user not configured")

    assert response.status_code == 422, "Should validate required fields"


# ============================================
# Update Operations (Admin Only)
# ============================================

@pytest.mark.asyncio
async def test_update_bakery_requires_admin(
    authenticated_client: httpx.AsyncClient
):
    """Test that regular users cannot update bakeries"""
    # Get a bakery to update
    bakeries = await authenticated_client.get("/bakeries?page=1&limit=1")
    if not bakeries.json()["items"]:
        pytest.skip("No bakeries to test update")

    bakery_id = bakeries.json()["items"][0]["id"]

    response = await authenticated_client.patch(
        f"/bakeries/{bakery_id}",
        json={"name": "Updated Name"}
    )

    assert response.status_code == 403, "Should require admin privileges"


@pytest.mark.asyncio
async def test_update_bakery_as_admin(
    admin_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test bakery update as admin user"""
    # First create a bakery
    create_response = await admin_client.post("/bakeries", json=sample_bakery_data)

    # Skip if admin not configured
    if create_response.status_code == 401:
        pytest.skip("Admin user not configured")

    if create_response.status_code not in [200, 201]:
        pytest.skip("Cannot create bakery for update test")

    bakery_id = create_response.json()["id"]

    # Update the bakery
    updated_name = "Updated Test Bakery"
    update_response = await admin_client.patch(
        f"/bakeries/{bakery_id}",
        json={"name": updated_name}
    )

    assert update_response.status_code == 200, f"Failed to update bakery: {update_response.text}"

    data = update_response.json()
    assert data["name"] == updated_name, "Name should be updated"

    # Cleanup
    await admin_client.delete(f"/bakeries/{bakery_id}")


# ============================================
# Delete Operations (Admin Only)
# ============================================

@pytest.mark.asyncio
async def test_delete_bakery_requires_admin(
    authenticated_client: httpx.AsyncClient
):
    """Test that regular users cannot delete bakeries"""
    # Get a bakery ID
    bakeries = await authenticated_client.get("/bakeries?page=1&limit=1")
    if not bakeries.json()["items"]:
        pytest.skip("No bakeries to test delete")

    bakery_id = bakeries.json()["items"][0]["id"]

    response = await authenticated_client.delete(f"/bakeries/{bakery_id}")

    assert response.status_code == 403, "Should require admin privileges"


@pytest.mark.asyncio
async def test_delete_bakery_as_admin(
    admin_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test bakery deletion as admin user"""
    # First create a bakery to delete
    create_response = await admin_client.post("/bakeries", json=sample_bakery_data)

    # Skip if admin not configured
    if create_response.status_code == 401:
        pytest.skip("Admin user not configured")

    if create_response.status_code not in [200, 201]:
        pytest.skip("Cannot create bakery for delete test")

    bakery_id = create_response.json()["id"]

    # Delete the bakery
    delete_response = await admin_client.delete(f"/bakeries/{bakery_id}")

    assert delete_response.status_code in [200, 204], f"Failed to delete bakery: {delete_response.text}"

    # Verify it's deleted
    get_response = await admin_client.get(f"/bakeries/{bakery_id}")
    assert get_response.status_code == 404, "Bakery should no longer exist"


@pytest.mark.asyncio
async def test_delete_nonexistent_bakery(admin_client: httpx.AsyncClient):
    """Test that deleting non-existent bakery returns 404"""
    response = await admin_client.delete("/bakeries/99999999")

    # Skip if admin not configured
    if response.status_code == 401:
        pytest.skip("Admin user not configured")

    assert response.status_code == 404, "Should return 404 for non-existent bakery"


# ============================================
# Bakery Statistics
# ============================================

@pytest.mark.asyncio
async def test_bakery_includes_statistics(api_client: httpx.AsyncClient):
    """Test that bakery details include review statistics"""
    # Get a bakery
    bakeries = await api_client.get("/bakeries?page=1&limit=1")
    if not bakeries.json()["items"]:
        pytest.skip("No bakeries to test")

    bakery_id = bakeries.json()["items"][0]["id"]

    response = await api_client.get(f"/bakeries/{bakery_id}")
    data = response.json()

    # Should include stats (even if 0 reviews)
    assert "average_rating" in data or "avgRating" in data, "Should include average rating"
    assert "review_count" in data or "reviewCount" in data, "Should include review count"
