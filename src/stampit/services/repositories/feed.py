"""Feed queries: a viewer's not-yet-seen friend stamps, and seen-tracking."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from stampit.entities import Stamp, StampView, StampVisibility

# Which visibilities can appear in a friend's feed (private never does).
_FEED_VISIBILITIES = (StampVisibility.friends, StampVisibility.link)


def _unseen_condition(viewer_id: uuid.UUID, friend_ids: list[uuid.UUID]):
    seen = select(StampView.id).where(
        StampView.stamp_id == Stamp.id, StampView.viewer_id == viewer_id
    )
    return (
        Stamp.owner_id.in_(friend_ids),
        Stamp.deleted_at.is_(None),
        Stamp.visibility.in_(_FEED_VISIBILITIES),
        ~seen.exists(),
    )


class FeedRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def next_unseen(
        self, viewer_id: uuid.UUID, friend_ids: list[uuid.UUID], *, limit: int = 20
    ) -> list[Stamp]:
        if not friend_ids:
            return []
        res = await self.session.execute(
            select(Stamp)
            .where(*_unseen_condition(viewer_id, friend_ids))
            .order_by(Stamp.created_at.desc())
            .limit(limit)
        )
        return list(res.scalars().all())

    async def count_unseen(
        self, viewer_id: uuid.UUID, friend_ids: list[uuid.UUID]
    ) -> int:
        if not friend_ids:
            return 0
        res = await self.session.execute(
            select(func.count())
            .select_from(Stamp)
            .where(*_unseen_condition(viewer_id, friend_ids))
        )
        return int(res.scalar_one())

    async def mark_seen(self, viewer_id: uuid.UUID, stamp_id: uuid.UUID) -> None:
        stmt = (
            pg_insert(StampView)
            .values(viewer_id=viewer_id, stamp_id=stamp_id)
            .on_conflict_do_nothing(index_elements=["stamp_id", "viewer_id"])
        )
        await self.session.execute(stmt)
