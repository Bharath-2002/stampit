"""Shared async helpers for driving the API in tests."""

import json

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


async def befriend(client, a_token, b_token, b_id):
    """Make A and B friends via a request A -> B that B accepts."""
    await client.post("/friends/requests", json={"user_id": b_id}, headers=auth(a_token))
    incoming = await client.get("/friends/requests/incoming", headers=auth(b_token))
    request_id = incoming.json()[0]["id"]
    await client.post(f"/friends/requests/{request_id}/accept", headers=auth(b_token))


async def post_stamp(
    client, token, *, description=None, visibility="friends", definition=None
):
    data = json.dumps(
        {
            "definition": definition or {"template": "classic"},
            "description": description,
            "visibility": visibility,
        }
    )
    resp = await client.post(
        "/stamps",
        headers=auth(token),
        files={"image": ("stamp.jpg", b"fake-image-bytes", "image/jpeg")},
        data={"data": data},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()
