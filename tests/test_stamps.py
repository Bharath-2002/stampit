"""Stamp creation, listing, and visibility rules."""

from tests.helpers import auth, befriend, login, make_active, make_admin, post_stamp


async def test_create_and_list_own_stamps(client, google):
    admin = await make_admin(client, google)
    token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )

    first = await post_stamp(client, token, description="first")
    assert first["owner"]["username"] == "alice"
    assert first["image_url"].startswith("https://cdn.test/stamps/")
    assert first["definition"] == {"template": "classic"}

    await post_stamp(client, token, description="second")

    mine = await client.get("/stamps/me", headers=auth(token))
    assert mine.status_code == 200
    descriptions = [s["description"] for s in mine.json()]
    assert descriptions == ["second", "first"]  # newest first


async def test_non_active_user_cannot_post(client, google):
    data = await login(client, google, "u@example.com", "sub-u")
    resp = await client.post(
        "/stamps",
        headers=auth(data["access_token"]),
        files={"image": ("s.jpg", b"x", "image/jpeg")},
        data={"data": "{}"},
    )
    assert resp.status_code == 403


async def test_friend_visibility(client, google):
    admin = await make_admin(client, google)
    a_token, a_id = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, b_id = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    stamp = await post_stamp(client, a_token, visibility="friends")
    stamp_id = stamp["id"]

    # Not friends yet -> forbidden.
    denied = await client.get(f"/stamps/{stamp_id}", headers=auth(b_token))
    assert denied.status_code == 403

    # After befriending -> visible.
    await befriend(client, a_token, b_token, b_id)
    allowed = await client.get(f"/stamps/{stamp_id}", headers=auth(b_token))
    assert allowed.status_code == 200
    assert allowed.json()["owner"]["username"] == "alice"


async def test_private_hidden_link_public(client, google):
    admin = await make_admin(client, google)
    a_token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, _ = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )

    private = await post_stamp(client, a_token, visibility="private")
    hidden = await client.get(f"/stamps/{private['id']}", headers=auth(b_token))
    assert hidden.status_code == 404  # existence hidden from non-owners

    linked = await post_stamp(client, a_token, visibility="link")
    shared = await client.get(f"/stamps/{linked['id']}", headers=auth(b_token))
    assert shared.status_code == 200

    # Owner can always see their private stamp.
    own = await client.get(f"/stamps/{private['id']}", headers=auth(a_token))
    assert own.status_code == 200
