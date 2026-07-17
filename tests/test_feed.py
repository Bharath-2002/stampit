"""Friend feed: ordering, seen-tracking, all-done, and exclusions."""

from tests.helpers import auth, befriend, make_active, make_admin, post_stamp


async def test_feed_shows_friend_stamps_newest_first(client, google):
    admin = await make_admin(client, google)
    a_token, a_id = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, b_id = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    await befriend(client, a_token, b_token, b_id)

    await post_stamp(client, b_token, description="older")
    await post_stamp(client, b_token, description="newer")

    feed = await client.get("/feed/next", headers=auth(a_token))
    assert feed.status_code == 200
    body = feed.json()
    assert [s["description"] for s in body["stamps"]] == ["newer", "older"]
    assert body["remaining"] == 2
    assert body["all_done"] is False


async def test_seen_tracking_and_all_done(client, google):
    admin = await make_admin(client, google)
    a_token, a_id = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, b_id = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    await befriend(client, a_token, b_token, b_id)
    s1 = await post_stamp(client, b_token, description="one")
    s2 = await post_stamp(client, b_token, description="two")

    seen1 = await client.post(f"/feed/{s1['id']}/seen", headers=auth(a_token))
    assert seen1.json()["remaining"] == 1

    # Only the unseen stamp remains in the feed.
    feed = await client.get("/feed/next", headers=auth(a_token))
    assert [s["id"] for s in feed.json()["stamps"]] == [s2["id"]]

    seen2 = await client.post(f"/feed/{s2['id']}/seen", headers=auth(a_token))
    assert seen2.json()["all_done"] is True

    done = await client.get("/feed/next", headers=auth(a_token))
    assert done.json()["stamps"] == []
    assert done.json()["all_done"] is True

    # Marking the same stamp again is idempotent.
    again = await client.post(f"/feed/{s1['id']}/seen", headers=auth(a_token))
    assert again.json()["remaining"] == 0


async def test_feed_excludes_non_friends_self_and_private(client, google):
    admin = await make_admin(client, google)
    a_token, a_id = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, b_id = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    c_token, _ = await make_active(
        client, google, admin, email="c@example.com", sub="sc", username="carol"
    )
    await befriend(client, a_token, b_token, b_id)

    await post_stamp(client, a_token, description="my own")        # self
    await post_stamp(client, c_token, description="stranger")      # not a friend
    await post_stamp(client, b_token, description="friend private", visibility="private")
    await post_stamp(client, b_token, description="friend public")

    feed = await client.get("/feed/next", headers=auth(a_token))
    descriptions = [s["description"] for s in feed.json()["stamps"]]
    assert descriptions == ["friend public"]
