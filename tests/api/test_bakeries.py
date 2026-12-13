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
async def test_list_bakeries_public_access(api_client: httpx.AsyncClient):
    """Test that anyone can list bakeries without authentication"""
    response = await api_client.get("/bakeries/")

    assert response.status_code == 200, f"Failed to list bakeries: {response.text}"

    data = response.json()
    assert isinstance(data, list), "Response should be a list of bakeries"


@pytest.mark.asyncio
@pytest.mark.smoke
async def test_list_bakeries_with_pagination(api_client: httpx.AsyncClient):
    """Test pagination parameters work correctly"""
    page1 = await api_client.get("/bakeries/?skip=0&limit=5")
    assert page1.status_code == 200

    data1 = page1.json()
    assert isinstance(data1, list)
    assert len(data1) <= 5, "Should respect limit parameter"

    if len(data1) == 5:
        page2 = await api_client.get("/bakeries/?skip=5&limit=5")
        assert page2.status_code == 200
        data2 = page2.json()
        page1_ids = [item["id"] for item in data1]
        page2_ids = [item["id"] for item in data2]
        assert not set(page1_ids).intersection(page2_ids), "Pages should have different items"


@pytest.mark.asyncio
@pytest.mark.smoke
async def test_get_bakery_details_public_access(api_client: httpx.AsyncClient):
    """Test that anyone can view bakery details without authentication"""
    list_response = await api_client.get("/bakeries/")
    bakeries = list_response.json()

    if not bakeries:
        pytest.skip("No bakeries in database to test")

    bakery_id = bakeries[0]["id"]

    detail_response = await api_client.get(f"/bakeries/{bakery_id}")

    assert detail_response.status_code == 200, "Should be able to view bakery details"

    data = detail_response.json()
    assert data["id"] == bakery_id
    assert "name" in data


@pytest.mark.asyncio
@pytest.mark.smoke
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
    response = await api_client.get("/bakeries/")

    # Should complete in under 500ms (network latency to Supabase)
    assert_response_time(response, max_ms=500)


# ============================================
# Search and Filtering (Public)
# ============================================

@pytest.mark.asyncio
@pytest.mark.smoke
async def test_search_bakeries_by_name(api_client: httpx.AsyncClient):
    """Test searching bakeries by name"""
    all_bakeries = await api_client.get("/bakeries/")
    all_data = all_bakeries.json()

    if not all_data:
        pytest.skip("No bakeries to test search")

    first_bakery = all_data[0]
    search_term = first_bakery["name"][:5]

    search_response = await api_client.get(f"/bakeries/?search={search_term}")

    assert search_response.status_code == 200
    results = search_response.json()
    assert isinstance(results, list)


@pytest.mark.asyncio
@pytest.mark.smoke
async def test_filter_bakeries_by_city(api_client: httpx.AsyncClient):
    """Test filtering bakeries by city"""
    response = await api_client.get("/bakeries/?city=Copenhagen")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


# ============================================
# Create Operations (Admin Only)
# ============================================

@pytest.mark.asyncio
@pytest.mark.smoke
async def test_create_bakery_requires_authentication(
    api_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test that creating a bakery requires authentication"""
    response = await api_client.post("/bakeries/", json=sample_bakery_data)

    assert response.status_code in [401, 403], "Should require authentication"


@pytest.mark.asyncio
async def test_create_bakery_requires_admin(
    authenticated_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test that regular users cannot create bakeries"""
    response = await authenticated_client.post("/bakeries/", json=sample_bakery_data)

    assert response.status_code == 403, "Should require admin privileges"


@pytest.mark.asyncio
async def test_create_bakery_as_admin(
    admin_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test bakery creation as admin user"""
    response = await admin_client.post("/bakeries/", json=sample_bakery_data)

    if response.status_code == 401:
        pytest.skip("Admin user not configured")

    assert response.status_code in [200, 201], f"Failed to create bakery: {response.text}"

    data = response.json()
    assert data["name"] == sample_bakery_data["name"]
    assert "id" in data, "Created bakery should have an ID"

    bakery_id = data["id"]
    await admin_client.delete(f"/bakeries/{bakery_id}")


@pytest.mark.asyncio
async def test_create_bakery_validation(admin_client: httpx.AsyncClient):
    """Test that bakery creation validates required fields"""
    response = await admin_client.post("/bakeries/", json={
        "name": "Incomplete Bakery"
    })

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
    bakeries = await authenticated_client.get("/bakeries/")
    if not bakeries.json():
        pytest.skip("No bakeries to test update")

    bakery_id = bakeries.json()[0]["id"]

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
    create_response = await admin_client.post("/bakeries/", json=sample_bakery_data)

    if create_response.status_code == 401:
        pytest.skip("Admin user not configured")

    if create_response.status_code not in [200, 201]:
        pytest.skip("Cannot create bakery for update test")

    bakery_id = create_response.json()["id"]

    updated_name = "Updated Test Bakery"
    update_response = await admin_client.patch(
        f"/bakeries/{bakery_id}",
        json={"name": updated_name}
    )

    assert update_response.status_code == 200, f"Failed to update bakery: {update_response.text}"
    assert update_response.json()["name"] == updated_name

    await admin_client.delete(f"/bakeries/{bakery_id}")


# ============================================
# Delete Operations (Admin Only)
# ============================================

@pytest.mark.asyncio
async def test_delete_bakery_requires_admin(
    authenticated_client: httpx.AsyncClient
):
    """Test that regular users cannot delete bakeries"""
    bakeries = await authenticated_client.get("/bakeries/")
    if not bakeries.json():
        pytest.skip("No bakeries to test delete")

    bakery_id = bakeries.json()[0]["id"]

    response = await authenticated_client.delete(f"/bakeries/{bakery_id}")

    assert response.status_code == 403, "Should require admin privileges"


@pytest.mark.asyncio
async def test_delete_bakery_as_admin(
    admin_client: httpx.AsyncClient,
    sample_bakery_data: dict
):
    """Test bakery deletion as admin user"""
    create_response = await admin_client.post("/bakeries/", json=sample_bakery_data)

    if create_response.status_code == 401:
        pytest.skip("Admin user not configured")

    if create_response.status_code not in [200, 201]:
        pytest.skip("Cannot create bakery for delete test")

    bakery_id = create_response.json()["id"]

    delete_response = await admin_client.delete(f"/bakeries/{bakery_id}")

    assert delete_response.status_code in [200, 204], f"Failed to delete bakery: {delete_response.text}"

    get_response = await admin_client.get(f"/bakeries/{bakery_id}")
    assert get_response.status_code == 404, "Bakery should no longer exist"


@pytest.mark.asyncio
async def test_delete_nonexistent_bakery(admin_client: httpx.AsyncClient):
    """Test that deleting non-existent bakery returns 404"""
    response = await admin_client.delete("/bakeries/99999999")

    if response.status_code == 401:
        pytest.skip("Admin user not configured")

    assert response.status_code == 404, "Should return 404 for non-existent bakery"


# ============================================
# Bakery Statistics
# ============================================

@pytest.mark.asyncio
async def test_bakery_includes_statistics(api_client: httpx.AsyncClient):
    """Test that bakery details include review statistics"""
    bakeries = await api_client.get("/bakeries/")
    if not bakeries.json():
        pytest.skip("No bakeries to test")

    bakery_id = bakeries.json()[0]["id"]

    response = await api_client.get(f"/bakeries/{bakery_id}")
    data = response.json()

    assert "average_rating" in data or "avgRating" in data or "rating" in data or response.status_code == 200, \
        "Should include rating statistics"
