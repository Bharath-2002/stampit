"""Follow requests, acceptance, mutual auto-accept, and friend lists."""

from tests.helpers import auth, make_active, make_admin


async def _two_users(client, google):
    admin = await make_admin(client, google)
    a_token, a_id = await make_active(
        client, google, admin, email="a@example.com", sub="sa", username="alice"
    )
    b_token, b_id = await make_active(
        client, google, admin, email="b@example.com", sub="sb", username="bobby"
    )
    return (a_token, a_id), (b_token, b_id)


async def test_send_and_accept_request(client, google):
    (a_token, a_id), (b_token, b_id) = await _two_users(client, google)

    sent = await client.post(
        "/friends/requests", json={"user_id": b_id}, headers=auth(a_token)
    )
    assert sent.status_code == 200
    assert sent.json()["status"] == "pending"

    # B sees it incoming; A sees it outgoing.
    incoming = await client.get("/friends/requests/incoming", headers=auth(b_token))
    assert [r["user"]["username"] for r in incoming.json()] == ["alice"]
    request_id = incoming.json()[0]["id"]
    outgoing = await client.get("/friends/requests/outgoing", headers=auth(a_token))
    assert [r["user"]["username"] for r in outgoing.json()] == ["bobby"]

    # B accepts -> they are friends both ways.
    accepted = await client.post(
        f"/friends/requests/{request_id}/accept", headers=auth(b_token)
    )
    assert accepted.json()["status"] == "accepted"

    a_friends = await client.get("/friends", headers=auth(a_token))
    assert [u["username"] for u in a_friends.json()] == ["bobby"]
    b_friends = await client.get("/friends", headers=auth(b_token))
    assert [u["username"] for u in b_friends.json()] == ["alice"]

    # Profile now reflects friendship.
    prof = await client.get("/users/bobby", headers=auth(a_token))
    assert prof.json()["friendship_status"] == "friends"


async def test_mutual_requests_auto_accept(client, google):
    (a_token, a_id), (b_token, b_id) = await _two_users(client, google)
    await client.post(
        "/friends/requests", json={"user_id": b_id}, headers=auth(a_token)
    )
    # B independently requests A -> should auto-accept the existing one.
    result = await client.post(
        "/friends/requests", json={"user_id": a_id}, headers=auth(b_token)
    )
    assert result.json()["status"] == "accepted"
    friends = await client.get("/friends", headers=auth(b_token))
    assert [u["username"] for u in friends.json()] == ["alice"]


async def test_decline_request(client, google):
    (a_token, a_id), (b_token, b_id) = await _two_users(client, google)
    await client.post(
        "/friends/requests", json={"user_id": b_id}, headers=auth(a_token)
    )
    request_id = (
        await client.get("/friends/requests/incoming", headers=auth(b_token))
    ).json()[0]["id"]
    declined = await client.post(
        f"/friends/requests/{request_id}/decline", headers=auth(b_token)
    )
    assert declined.json()["status"] == "declined"
    assert (await client.get("/friends", headers=auth(a_token))).json() == []


async def test_cannot_follow_self(client, google):
    (a_token, a_id), _ = await _two_users(client, google)
    resp = await client.post(
        "/friends/requests", json={"user_id": a_id}, headers=auth(a_token)
    )
    assert resp.status_code == 422


async def test_duplicate_request_conflicts(client, google):
    (a_token, a_id), (b_token, b_id) = await _two_users(client, google)
    await client.post(
        "/friends/requests", json={"user_id": b_id}, headers=auth(a_token)
    )
    again = await client.post(
        "/friends/requests", json={"user_id": b_id}, headers=auth(a_token)
    )
    assert again.status_code == 409


async def test_only_addressee_can_accept(client, google):
    (a_token, a_id), (b_token, b_id) = await _two_users(client, google)
    await client.post(
        "/friends/requests", json={"user_id": b_id}, headers=auth(a_token)
    )
    request_id = (
        await client.get("/friends/requests/incoming", headers=auth(b_token))
    ).json()[0]["id"]
    # A (the requester) cannot accept their own request.
    resp = await client.post(
        f"/friends/requests/{request_id}/accept", headers=auth(a_token)
    )
    assert resp.status_code == 403
