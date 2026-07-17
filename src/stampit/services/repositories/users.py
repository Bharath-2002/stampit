"""Data access for User entities."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from stampit.entities import User, UserStatus


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        res = await self.session.execute(
            select(User).where(func.lower(User.email) == email.lower())
        )
        return res.scalar_one_or_none()

    async def get_by_google_sub(self, sub: str) -> User | None:
        res = await self.session.execute(select(User).where(User.google_sub == sub))
        return res.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        res = await self.session.execute(
            select(User).where(func.lower(User.username) == username.lower())
        )
        return res.scalar_one_or_none()

    async def username_taken(
        self, username: str, *, exclude_id: uuid.UUID | None = None
    ) -> bool:
        stmt = select(User.id).where(func.lower(User.username) == username.lower())
        if exclude_id is not None:
            stmt = stmt.where(User.id != exclude_id)
        res = await self.session.execute(stmt.limit(1))
        return res.first() is not None

    async def add(self, user: User) -> User:
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_many(self, user_ids: list[uuid.UUID]) -> list[User]:
        if not user_ids:
            return []
        res = await self.session.execute(select(User).where(User.id.in_(user_ids)))
        return list(res.scalars().all())

    async def list_by_status(self, status: UserStatus) -> list[User]:
        res = await self.session.execute(
            select(User).where(User.status == status).order_by(User.waitlisted_at.asc())
        )
        return list(res.scalars().all())

    async def search(
        self, query: str, *, exclude_id: uuid.UUID, limit: int = 20
    ) -> list[User]:
        like = f"%{query.lower()}%"
        res = await self.session.execute(
            select(User)
            .where(
                User.status == UserStatus.active,
                User.id != exclude_id,
                or_(
                    func.lower(User.username).like(like),
                    func.lower(User.display_name).like(like),
                ),
            )
            .order_by(User.username.asc())
            .limit(limit)
        )
        return list(res.scalars().all())
