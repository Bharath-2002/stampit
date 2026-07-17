"""Feed use cases: fetch the next unseen friend stamps and mark them seen."""

import uuid

from stampit.entities import Stamp, User
from stampit.services.errors import NotFoundError
from stampit.services.repositories import (
    FeedRepository,
    FriendshipRepository,
    StampRepository,
    UserRepository,
)


class FeedService:
    def __init__(
        self,
        feed: FeedRepository,
        friendships: FriendshipRepository,
        stamps: StampRepository,
        users: UserRepository,
    ):
        self._feed = feed
        self._friendships = friendships
        self._stamps = stamps
        self._users = users

    async def get_next(
        self, viewer: User, *, limit: int = 20
    ) -> tuple[list[tuple[Stamp, User]], int]:
        friend_ids = await self._friendships.friend_ids(viewer.id)
        stamps = await self._feed.next_unseen(viewer.id, friend_ids, limit=limit)
        remaining = await self._feed.count_unseen(viewer.id, friend_ids)

        owners = {
            u.id: u
            for u in await self._users.get_many([s.owner_id for s in stamps])
        }
        pairs = [(s, owners[s.owner_id]) for s in stamps if s.owner_id in owners]
        return pairs, remaining

    async def mark_seen(self, viewer: User, stamp_id: uuid.UUID) -> int:
        # Validate the stamp exists so we never write a dangling view row.
        if await self._stamps.get(stamp_id) is None:
            raise NotFoundError("Stamp not found")
        await self._feed.mark_seen(viewer.id, stamp_id)
        friend_ids = await self._friendships.friend_ids(viewer.id)
        return await self._feed.count_unseen(viewer.id, friend_ids)
