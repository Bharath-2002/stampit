"""Shared async helpers for driving the API in tests."""

from stampit.services.google_oauth import GoogleClaims


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def login(client, google, email, sub, name="User"):
    google.next = GoogleClaims(sub=sub, email=email, email_verified=True, name=name)
    resp = await client.post("/auth/google", json={"id_token": "fake"})
    assert resp.status_code == 200, resp.text
    return resp.json()


async def make_admin(client, google):
    data = await login(client, google, "admin@example.com", "sub-admin", "Admin")
    return data["access_token"]


async def make_active(
    client, google, admin_token, *, email, sub, username, name="User"
):
    """Full onboarding: login -> waitlist -> approve -> complete profile."""
    data = await login(client, google, email, sub, name)
    token = data["access_token"]
    user_id = data["user"]["id"]
    await client.post("/waitlist/join", headers=auth(token))
    approved = await client.post(
        f"/admin/waitlist/{user_id}/approve", headers=auth(admin_token)
    )
    assert approved.status_code == 200, approved.text
    profile = await client.post(
        "/users/me/profile", json={"username": username}, headers=auth(token)
    )
    assert profile.status_code == 200, profile.text
    return token, user_id
