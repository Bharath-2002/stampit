"""Data access for Collection entities and their stamp membership."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from stampit.entities import Collection, CollectionStamp, Stamp


class CollectionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, collection_id: uuid.UUID) -> Collection | None:
        return await self.session.get(Collection, collection_id)

    async def add(self, collection: Collection) -> Collection:
        self.session.add(collection)
        await self.session.flush()
        return collection

    async def delete(self, collection: Collection) -> None:
        await self.session.delete(collection)

    async def list_by_owner(self, owner_id: uuid.UUID) -> list[Collection]:
        res = await self.session.execute(
            select(Collection)
            .where(Collection.owner_id == owner_id)
            .order_by(Collection.created_at.desc())
        )
        return list(res.scalars().all())

    async def add_stamp(
        self, collection_id: uuid.UUID, stamp_id: uuid.UUID, *, position: int = 0
    ) -> None:
        # Idempotent: re-adding the same stamp is a no-op.
        stmt = (
            pg_insert(CollectionStamp)
            .values(
                collection_id=collection_id, stamp_id=stamp_id, position=position
            )
            .on_conflict_do_nothing(index_elements=["collection_id", "stamp_id"])
        )
        await self.session.execute(stmt)

    async def remove_stamp(
        self, collection_id: uuid.UUID, stamp_id: uuid.UUID
    ) -> None:
        await self.session.execute(
            delete(CollectionStamp).where(
                CollectionStamp.collection_id == collection_id,
                CollectionStamp.stamp_id == stamp_id,
            )
        )

    async def contains_stamp(
        self, collection_id: uuid.UUID, stamp_id: uuid.UUID
    ) -> bool:
        res = await self.session.execute(
            select(CollectionStamp.stamp_id).where(
                CollectionStamp.collection_id == collection_id,
                CollectionStamp.stamp_id == stamp_id,
            )
        )
        return res.first() is not None

    async def list_stamps(self, collection_id: uuid.UUID) -> list[Stamp]:
        res = await self.session.execute(
            select(Stamp)
            .join(CollectionStamp, CollectionStamp.stamp_id == Stamp.id)
            .where(
                CollectionStamp.collection_id == collection_id,
                Stamp.deleted_at.is_(None),
            )
            .order_by(CollectionStamp.position.asc(), CollectionStamp.added_at.desc())
        )
        return list(res.scalars().all())

    async def count_stamps(self, collection_id: uuid.UUID) -> int:
        res = await self.session.execute(
            select(func.count())
            .select_from(CollectionStamp)
            .where(CollectionStamp.collection_id == collection_id)
        )
        return int(res.scalar_one())
