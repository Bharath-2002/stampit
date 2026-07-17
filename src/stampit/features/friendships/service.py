"""Follow-request use cases: send, accept, decline, and list."""

import uuid
from datetime import UTC, datetime

from stampit.entities import Friendship, FriendshipStatus, User, UserStatus
from stampit.services.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from stampit.services.repositories import FriendshipRepository, UserRepository


class FriendshipsService:
    def __init__(self, friendships: FriendshipRepository, users: UserRepository):
        self._friendships = friendships
        self._users = users

    async def send_request(self, requester: User, target_id: uuid.UUID) -> Friendship:
        if target_id == requester.id:
            raise ValidationError("You cannot follow yourself")

        target = await self._users.get(target_id)
        if target is None or target.status is not UserStatus.active:
            raise NotFoundError("User not found")

        existing = await self._friendships.get_between(requester.id, target_id)
        if existing is not None:
            return self._reconcile_existing(existing, requester, target_id)

        return await self._friendships.add(
            Friendship(
                requester_id=requester.id,
                addressee_id=target_id,
                status=FriendshipStatus.pending,
            )
        )

    def _reconcile_existing(
        self, existing: Friendship, requester: User, target_id: uuid.UUID
    ) -> Friendship:
        if existing.status is FriendshipStatus.accepted:
            raise ConflictError("You are already friends")

        if existing.status is FriendshipStatus.pending:
            if existing.requester_id == requester.id:
                raise ConflictError("Request already sent")
            # They already invited us — accept it and become friends.
            existing.status = FriendshipStatus.accepted
            existing.responded_at = datetime.now(UTC)
            return existing

        # Previously declined — reopen as a fresh request from this requester.
        existing.requester_id = requester.id
        existing.addressee_id = target_id
        existing.status = FriendshipStatus.pending
        existing.responded_at = None
        return existing

    async def respond(
        self, user: User, friendship_id: uuid.UUID, *, accept: bool
    ) -> Friendship:
        friendship = await self._friendships.get(friendship_id)
        if friendship is None:
            raise NotFoundError("Request not found")
        if friendship.addressee_id != user.id:
            raise ForbiddenError("This request is not addressed to you")
        if friendship.status is not FriendshipStatus.pending:
            raise ConflictError("Request has already been answered")

        friendship.status = (
            FriendshipStatus.accepted if accept else FriendshipStatus.declined
        )
        friendship.responded_at = datetime.now(UTC)
        return friendship

    async def list_friends(self, user: User) -> list[User]:
        ids = await self._friendships.friend_ids(user.id)
        friends = await self._users.get_many(ids)
        friends.sort(key=lambda u: (u.username or "").lower())
        return friends

    async def list_incoming(self, user: User) -> list[tuple[Friendship, User]]:
        pending = await self._friendships.list_incoming_pending(user.id)
        return await self._pair_with_users(pending, lambda f: f.requester_id)

    async def list_outgoing(self, user: User) -> list[tuple[Friendship, User]]:
        pending = await self._friendships.list_outgoing_pending(user.id)
        return await self._pair_with_users(pending, lambda f: f.addressee_id)

    async def _pair_with_users(self, friendships, pick_id):
        by_id = {u.id: u for u in await self._users.get_many([pick_id(f) for f in friendships])}
        return [(f, by_id[pick_id(f)]) for f in friendships if pick_id(f) in by_id]
