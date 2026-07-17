"""Data access for Stamp entities."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from stampit.entities import Stamp


class StampRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, stamp_id: uuid.UUID) -> Stamp | None:
        stamp = await self.session.get(Stamp, stamp_id)
        if stamp is None or stamp.deleted_at is not None:
            return None
        return stamp

    async def add(self, stamp: Stamp) -> Stamp:
        self.session.add(stamp)
        await self.session.flush()
        return stamp

    async def list_by_owner(
        self, owner_id: uuid.UUID, *, limit: int = 50, offset: int = 0
    ) -> list[Stamp]:
        res = await self.session.execute(
            select(Stamp)
            .where(Stamp.owner_id == owner_id, Stamp.deleted_at.is_(None))
            .order_by(Stamp.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(res.scalars().all())

    async def count_by_owner(self, owner_id: uuid.UUID) -> int:
        res = await self.session.execute(
            select(func.count())
            .select_from(Stamp)
            .where(Stamp.owner_id == owner_id, Stamp.deleted_at.is_(None))
        )
        return int(res.scalar_one())

    async def get_many(self, stamp_ids: list[uuid.UUID]) -> list[Stamp]:
        if not stamp_ids:
            return []
        res = await self.session.execute(
            select(Stamp).where(
                Stamp.id.in_(stamp_ids), Stamp.deleted_at.is_(None)
            )
        )
        return list(res.scalars().all())
