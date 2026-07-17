"""End-to-end: Google login -> join waitlist -> admin approval + gating."""

from stampit.services.google_oauth import GoogleClaims


async def _login(client, google, email, sub, name="Test User"):
    google.next = GoogleClaims(sub=sub, email=email, email_verified=True, name=name)
    resp = await client.post("/auth/google", json={"id_token": "fake"})
    assert resp.status_code == 200, resp.text
    return resp.json()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def test_new_user_starts_in_new_status(client, google):
    data = await _login(client, google, "user@example.com", "sub-user")
    assert data["user"]["status"] == "new"
    assert data["user"]["role"] == "user"
    assert data["token_type"] == "bearer"


async def test_full_waitlist_and_approval_flow(client, google):
    # 1. Regular user logs in and joins the waitlist.
    user = await _login(client, google, "user@example.com", "sub-user")
    user_h = _auth(user["access_token"])

    joined = await client.post("/waitlist/join", headers=user_h)
    assert joined.status_code == 200
    assert joined.json()["status"] == "waitlisted"

    # Joining again is idempotent.
    assert (await client.post("/waitlist/join", headers=user_h)).status_code == 200

    # 2. Admin (email in ADMIN_EMAILS) logs in and gets the admin role.
    admin = await _login(client, google, "admin@example.com", "sub-admin")
    assert admin["user"]["role"] == "admin"
    admin_h = _auth(admin["access_token"])

    # 3. Admin sees exactly the one waitlisted user.
    listing = await client.get("/admin/waitlist", headers=admin_h)
    assert listing.status_code == 200
    entries = listing.json()
    assert [e["email"] for e in entries] == ["user@example.com"]
    user_id = entries[0]["id"]

    # 4. Admin approves -> status flips and the welcome email is dispatched.
    approved = await client.post(
        f"/admin/waitlist/{user_id}/approve", headers=admin_h
    )
    assert approved.status_code == 200, approved.text
    body = approved.json()
    assert body["status"] == "approved"
    assert body["email_sent"] is True

    # The user now reads as approved.
    me = await client.get("/auth/me", headers=user_h)
    assert me.json()["status"] == "approved"

    # Re-approving is a conflict.
    again = await client.post(f"/admin/waitlist/{user_id}/approve", headers=admin_h)
    assert again.status_code == 409


async def test_admin_endpoints_require_admin(client, google):
    user = await _login(client, google, "user@example.com", "sub-user")
    resp = await client.get("/admin/waitlist", headers=_auth(user["access_token"]))
    assert resp.status_code == 403


async def test_me_requires_auth(client):
    assert (await client.get("/auth/me")).status_code == 401
    bad = await client.get("/auth/me", headers=_auth("not-a-real-token"))
    assert bad.status_code == 401
