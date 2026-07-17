"""Data access for Friendship entities."""

import uuid

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from stampit.entities import Friendship, FriendshipStatus


class FriendshipRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, friendship_id: uuid.UUID) -> Friendship | None:
        return await self.session.get(Friendship, friendship_id)

    async def get_between(
        self, a: uuid.UUID, b: uuid.UUID
    ) -> Friendship | None:
        """Return the friendship row for this pair in either direction, if any."""
        res = await self.session.execute(
            select(Friendship).where(
                or_(
                    and_(
                        Friendship.requester_id == a, Friendship.addressee_id == b
                    ),
                    and_(
                        Friendship.requester_id == b, Friendship.addressee_id == a
                    ),
                )
            )
        )
        return res.scalar_one_or_none()

    async def add(self, friendship: Friendship) -> Friendship:
        self.session.add(friendship)
        await self.session.flush()
        return friendship

    async def friend_ids(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        res = await self.session.execute(
            select(Friendship).where(
                Friendship.status == FriendshipStatus.accepted,
                or_(
                    Friendship.requester_id == user_id,
                    Friendship.addressee_id == user_id,
                ),
            )
        )
        ids: list[uuid.UUID] = []
        for f in res.scalars().all():
            ids.append(f.addressee_id if f.requester_id == user_id else f.requester_id)
        return ids

    async def list_incoming_pending(self, user_id: uuid.UUID) -> list[Friendship]:
        res = await self.session.execute(
            select(Friendship)
            .where(
                Friendship.addressee_id == user_id,
                Friendship.status == FriendshipStatus.pending,
            )
            .order_by(Friendship.created_at.desc())
        )
        return list(res.scalars().all())

    async def list_outgoing_pending(self, user_id: uuid.UUID) -> list[Friendship]:
        res = await self.session.execute(
            select(Friendship)
            .where(
                Friendship.requester_id == user_id,
                Friendship.status == FriendshipStatus.pending,
            )
            .order_by(Friendship.created_at.desc())
        )
        return list(res.scalars().all())
