"""Profile completion, username rules, search, and public profiles."""

from tests.helpers import auth, login, make_active, make_admin


async def test_complete_profile_activates_user(client, google):
    admin = await make_admin(client, google)
    data = await login(client, google, "u@example.com", "sub-u")
    token = data["access_token"]
    await client.post("/waitlist/join", headers=auth(token))
    await client.post(
        f"/admin/waitlist/{data['user']['id']}/approve", headers=auth(admin)
    )

    resp = await client.post(
        "/users/me/profile",
        json={"username": "Bharath_2002", "display_name": "Bharath"},
        headers=auth(token),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "active"
    assert body["username"] == "bharath_2002"  # normalized to lowercase
    assert body["display_name"] == "Bharath"


async def test_new_user_cannot_set_profile(client, google):
    data = await login(client, google, "u@example.com", "sub-u")
    resp = await client.post(
        "/users/me/profile",
        json={"username": "someone"},
        headers=auth(data["access_token"]),
    )
    assert resp.status_code == 403


async def test_username_must_be_unique(client, google):
    admin = await make_admin(client, google)
    await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="taken_name"
    )
    # Second user tries the same username.
    data = await login(client, google, "b@example.com", "sb")
    token = data["access_token"]
    await client.post("/waitlist/join", headers=auth(token))
    await client.post(
        f"/admin/waitlist/{data['user']['id']}/approve", headers=auth(admin)
    )
    resp = await client.post(
        "/users/me/profile", json={"username": "Taken_Name"}, headers=auth(token)
    )
    assert resp.status_code == 409


async def test_invalid_username_rejected(client, google):
    admin = await make_admin(client, google)
    data = await login(client, google, "u@example.com", "sub-u")
    token = data["access_token"]
    await client.post("/waitlist/join", headers=auth(token))
    await client.post(
        f"/admin/waitlist/{data['user']['id']}/approve", headers=auth(admin)
    )
    for bad in ["ab", "1abc", "has space", "admin"]:
        resp = await client.post(
            "/users/me/profile", json={"username": bad}, headers=auth(token)
        )
        assert resp.status_code == 422, f"{bad!r} should be rejected"


async def test_username_availability(client, google):
    admin = await make_admin(client, google)
    await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    bob_token, _ = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )

    # Bob sees alice's name as taken and a fresh name as free.
    taken = await client.get(
        "/users/username-available", params={"username": "alice"}, headers=auth(bob_token)
    )
    assert taken.json()["available"] is False
    free = await client.get(
        "/users/username-available", params={"username": "freebie"}, headers=auth(bob_token)
    )
    assert free.json()["available"] is True

    # Bob's own current name reads as available (he may keep it when editing).
    own = await client.get(
        "/users/username-available", params={"username": "bobby"}, headers=auth(bob_token)
    )
    assert own.json()["available"] is True


async def test_search_and_public_profile(client, google):
    admin = await make_admin(client, google)
    a_token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa",
        username="alice", name="Alice A",
    )
    await make_active(
        client, google, admin, email="b@example.com", sub="sb",
        username="bobby", name="Bob B",
    )

    found = await client.get(
        "/users/search", params={"q": "bob"}, headers=auth(a_token)
    )
    assert found.status_code == 200
    assert [u["username"] for u in found.json()] == ["bobby"]

    profile = await client.get("/users/bobby", headers=auth(a_token))
    assert profile.status_code == 200
    body = profile.json()
    assert body["username"] == "bobby"
    assert body["stamp_count"] == 0
    assert body["friendship_status"] == "none"

    missing = await client.get("/users/ghost", headers=auth(a_token))
    assert missing.status_code == 404


async def test_avatar_upload(client, google):
    admin = await make_admin(client, google)
    token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    resp = await client.post(
        "/users/me/avatar",
        headers=auth(token),
        files={"file": ("me.jpg", b"fake-image-bytes", "image/jpeg")},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["avatar_url"].startswith("https://cdn.test/avatars/")
