"""Collection CRUD, membership, cover behavior, and highlight visibility."""

from tests.helpers import auth, befriend, make_active, make_admin, post_stamp


async def test_collection_lifecycle(client, google):
    admin = await make_admin(client, google)
    token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    s1 = await post_stamp(client, token, description="one")
    s2 = await post_stamp(client, token, description="two")

    created = await client.post(
        "/collections", json={"title": "Doors"}, headers=auth(token)
    )
    assert created.status_code == 200
    coll_id = created.json()["id"]
    assert created.json()["stamp_count"] == 0

    # First added stamp becomes the cover automatically.
    added = await client.post(
        f"/collections/{coll_id}/stamps",
        json={"stamp_id": s1["id"]},
        headers=auth(token),
    )
    assert added.json()["stamp_count"] == 1
    assert added.json()["cover_image_url"] == s1["image_url"]

    await client.post(
        f"/collections/{coll_id}/stamps",
        json={"stamp_id": s2["id"]},
        headers=auth(token),
    )

    detail = await client.get(f"/collections/{coll_id}", headers=auth(token))
    assert detail.status_code == 200
    assert detail.json()["stamp_count"] == 2
    assert {s["description"] for s in detail.json()["stamps"]} == {"one", "two"}

    # Change cover to the second stamp.
    updated = await client.patch(
        f"/collections/{coll_id}",
        json={"cover_stamp_id": s2["id"]},
        headers=auth(token),
    )
    assert updated.json()["cover_image_url"] == s2["image_url"]

    # Remove a stamp.
    removed = await client.request(
        "DELETE", f"/collections/{coll_id}/stamps/{s2['id']}", headers=auth(token)
    )
    assert removed.json()["stamp_count"] == 1


async def test_cannot_add_foreign_stamp(client, google):
    admin = await make_admin(client, google)
    a_token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, _ = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    b_stamp = await post_stamp(client, b_token)
    coll = await client.post(
        "/collections", json={"title": "Mine"}, headers=auth(a_token)
    )
    resp = await client.post(
        f"/collections/{coll.json()['id']}/stamps",
        json={"stamp_id": b_stamp["id"]},
        headers=auth(a_token),
    )
    assert resp.status_code == 403


async def test_cover_must_be_member(client, google):
    admin = await make_admin(client, google)
    token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    loose_stamp = await post_stamp(client, token)
    coll = await client.post(
        "/collections", json={"title": "Empty"}, headers=auth(token)
    )
    resp = await client.patch(
        f"/collections/{coll.json()['id']}",
        json={"cover_stamp_id": loose_stamp["id"]},
        headers=auth(token),
    )
    assert resp.status_code == 422


async def test_highlights_visible_to_friends_only(client, google):
    admin = await make_admin(client, google)
    a_token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, b_id = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    await client.post("/collections", json={"title": "Trip"}, headers=auth(a_token))

    # Stranger cannot view Alice's collections.
    denied = await client.get("/collections/user/alice", headers=auth(b_token))
    assert denied.status_code == 403

    await befriend(client, a_token, b_token, b_id)
    allowed = await client.get("/collections/user/alice", headers=auth(b_token))
    assert allowed.status_code == 200
    assert [c["title"] for c in allowed.json()] == ["Trip"]


async def test_delete_collection(client, google):
    admin = await make_admin(client, google)
    token, _ = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    coll = await client.post(
        "/collections", json={"title": "Temp"}, headers=auth(token)
    )
    coll_id = coll.json()["id"]
    deleted = await client.delete(f"/collections/{coll_id}", headers=auth(token))
    assert deleted.status_code == 204
    gone = await client.get(f"/collections/{coll_id}", headers=auth(token))
    assert gone.status_code == 404
