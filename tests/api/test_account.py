"""
Account changes with a real Supabase Auth (STATUS H-9, H-11), and deleting the
account and downloading its data (GDPR, crumbcompass-backend#40).

These need the backend logged in through a Supabase Auth, which in CI is the
throwaway local one (.github/workflows/e2e.yml). The email-change test also
reads the confirmation mails from that local stack's mail catcher (Mailpit,
MAILPIT_URL), so it is skipped where none runs. Never point these at the live
project: they create accounts.
"""

import os
import re
import uuid
from html import unescape

import secrets

import httpx
import pytest

pytestmark = [pytest.mark.api, pytest.mark.auth]

PASSWORD = "Aa1!" + secrets.token_urlsafe(12)  # random per run
MAILPIT_URL = os.getenv("MAILPIT_URL", "http://127.0.0.1:54324")


async def _register(client: httpx.AsyncClient, prefix: str) -> dict:
    tag = uuid.uuid4().hex[:10]
    email = f"{prefix}-{tag}@example.com"
    response = await client.post("/auth/register", json={
        "email": email, "password": PASSWORD, "username": f"{prefix}{tag}",
    })
    if response.status_code == 503:
        pytest.skip(f"Backend auth unavailable: {response.text}")
    assert response.status_code in (200, 201), response.text
    data = response.json()
    assert "access_token" in data, "Sign-up needs email confirmations off (local Supabase default)"
    return {"email": email, "id": data["user"]["id"], "token": data["access_token"]}


async def _login(client: httpx.AsyncClient, email: str, password: str = PASSWORD) -> httpx.Response:
    return await client.post("/auth/login", json={"email": email, "password": password})


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_change_password(api_client: httpx.AsyncClient):
    """H-9: a wrong current password is refused; afterwards only the new password works."""
    user = await _register(api_client, "pw")
    url = f"/users/{user['id']}/change-password"

    wrong = await api_client.post(url, headers=_auth(user["token"]), json={
        "current_password": "NotMyPassword123!", "new_password": "NewPassword456!",
    })
    assert wrong.status_code in (400, 401), wrong.text

    ok = await api_client.post(url, headers=_auth(user["token"]), json={
        "current_password": PASSWORD, "new_password": "NewPassword456!",
    })
    assert ok.status_code == 200, ok.text

    assert (await _login(api_client, user["email"])).status_code == 401
    assert (await _login(api_client, user["email"], "NewPassword456!")).status_code == 200


@pytest.mark.asyncio
async def test_admin_changes_another_users_email(
    api_client: httpx.AsyncClient, admin_client: httpx.AsyncClient
):
    """H-11: an admin's email change is instant, and the user keeps the same profile."""
    user = await _register(api_client, "adm")
    new_email = f"adm-new-{uuid.uuid4().hex[:10]}@example.com"

    response = await admin_client.patch(f"/users/{user['id']}", json={"email": new_email})
    assert response.status_code == 200, response.text
    assert response.json()["email"] == new_email

    login = await _login(api_client, new_email)
    assert login.status_code == 200, login.text
    profile = await api_client.get("/auth/profile", headers=_auth(login.json()["access_token"]))
    assert profile.json()["id"] == user["id"]
    assert (await _login(api_client, user["email"])).status_code == 401


@pytest.mark.asyncio
async def test_own_email_change_after_confirmation_link(api_client: httpx.AsyncClient):
    """H-11 (C-8): your own email change waits for the link, then you are still the same profile."""
    async with httpx.AsyncClient(base_url=MAILPIT_URL, timeout=10) as mail:
        try:
            await mail.get("/api/v1/messages")
        except httpx.HTTPError:
            pytest.skip(f"No mail catcher at {MAILPIT_URL}")

        user = await _register(api_client, "own")
        new_email = f"own-new-{uuid.uuid4().hex[:10]}@example.com"

        response = await api_client.patch(
            f"/users/{user['id']}", headers=_auth(user["token"]), json={"email": new_email}
        )
        assert response.status_code == 200, response.text
        assert response.json()["email"] == user["email"], "email must not change before the link"
        assert response.json()["pendingEmail"] == new_email

        # Supabase mails a link to the old and the new address. Open every one;
        # once the change is complete a later link answers otp_expired, which is fine.
        links = []
        for address in (user["email"], new_email):
            found = (await mail.get("/api/v1/search", params={"query": f"to:{address}"})).json()
            for message in found["messages"]:
                text = (await mail.get(f"/api/v1/message/{message['ID']}")).json()["Text"]
                links += [unescape(m).rstrip(")") for m in re.findall(r"https?://\S+/verify\?\S+", text)]
        assert links, "no confirmation mail arrived"
        async with httpx.AsyncClient(timeout=10) as browser:
            for link in links:
                await browser.get(link)

    login = await _login(api_client, new_email)
    assert login.status_code == 200, login.text
    profile = await api_client.get("/auth/profile", headers=_auth(login.json()["access_token"]))
    assert profile.json()["id"] == user["id"]
    assert profile.json()["email"] == new_email
    assert profile.json().get("pendingEmail") is None
    assert (await _login(api_client, user["email"])).status_code == 401


async def _first_bakery_id(client: httpx.AsyncClient) -> int:
    return (await client.get("/bakeries/")).json()[0]["id"]


@pytest.mark.asyncio
async def test_download_own_data_and_delete_own_account(api_client: httpx.AsyncClient):
    """The file holds the profile and the review; after deleting, the login, profile and review are gone."""
    user = await _register(api_client, "del")
    bakery_id = await _first_bakery_id(api_client)
    text = f"Written by someone who leaves {uuid.uuid4().hex[:10]}"
    review = await api_client.post("/reviews/bakery", headers=_auth(user["token"]), json={
        "review": text, "overallRating": 7, "bakeryId": bakery_id,
    })
    assert review.status_code == 201, review.text

    export = await api_client.get(f"/users/{user['id']}/export", headers=_auth(user["token"]))
    assert export.status_code == 200, export.text
    assert export.json()["profile"]["email"] == user["email"]
    assert [r["review"] for r in export.json()["bakeryReviews"]] == [text]

    url = f"/users/{user['id']}/delete-account"
    wrong = await api_client.post(url, headers=_auth(user["token"]), json={"current_password": "NotMyPassword123!"})
    assert wrong.status_code == 400, wrong.text
    assert (await _login(api_client, user["email"])).status_code == 200, "a wrong password must delete nothing"

    deleted = await api_client.post(url, headers=_auth(user["token"]), json={"current_password": PASSWORD})
    assert deleted.status_code == 204, deleted.text

    assert (await _login(api_client, user["email"])).status_code == 401
    assert (await api_client.get("/auth/profile", headers=_auth(user["token"]))).status_code == 404
    reviews = (await api_client.get(f"/reviews/bakery/bakery/{bakery_id}")).json()
    assert text not in [r["review"] for r in reviews]

    # Nothing is left at the login provider either: the address is free again.
    again = await api_client.post("/auth/register", json={
        "email": user["email"], "password": PASSWORD, "username": f"again{uuid.uuid4().hex[:10]}",
    })
    assert again.status_code == 201, again.text


@pytest.mark.asyncio
async def test_admin_delete_also_removes_the_login(
    api_client: httpx.AsyncClient, admin_client: httpx.AsyncClient
):
    """Before, only the profile went, and the next login made a new, empty one."""
    user = await _register(api_client, "gone")
    response = await admin_client.delete(f"/users/{user['id']}")
    assert response.status_code == 204, response.text
    assert (await _login(api_client, user["email"])).status_code == 401
