"""Collection use cases: CRUD, membership, cover, and profile highlights."""

import uuid

from stampit.entities import (
    Collection,
    FriendshipStatus,
    Stamp,
    User,
    UserStatus,
)
from stampit.services.errors import (
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from stampit.services.repositories import (
    CollectionRepository,
    FriendshipRepository,
    StampRepository,
    UserRepository,
)

# (collection, cover stamp or None, stamp count)
CollectionCard = tuple[Collection, Stamp | None, int]


class CollectionsService:
    def __init__(
        self,
        collections: CollectionRepository,
        stamps: StampRepository,
        friendships: FriendshipRepository,
        users: UserRepository,
    ):
        self._collections = collections
        self._stamps = stamps
        self._friendships = friendships
        self._users = users

    # ── writes (owner only) ─────────────────────────────────────────────
    async def create(self, owner: User, title: str) -> Collection:
        return await self._collections.add(
            Collection(owner_id=owner.id, title=title.strip())
        )

    async def update(
        self,
        owner: User,
        collection_id: uuid.UUID,
        *,
        title: str | None,
        cover_stamp_id: uuid.UUID | None,
    ) -> Collection:
        collection = await self._load_owned(owner, collection_id)
        if title is not None:
            collection.title = title.strip()
        if cover_stamp_id is not None:
            if not await self._collections.contains_stamp(
                collection_id, cover_stamp_id
            ):
                raise ValidationError("Cover must be a stamp in this collection")
            collection.cover_stamp_id = cover_stamp_id
        return collection

    async def delete(self, owner: User, collection_id: uuid.UUID) -> None:
        collection = await self._load_owned(owner, collection_id)
        await self._collections.delete(collection)

    async def add_stamp(
        self, owner: User, collection_id: uuid.UUID, stamp_id: uuid.UUID
    ) -> Collection:
        collection = await self._load_owned(owner, collection_id)
        stamp = await self._stamps.get(stamp_id)
        if stamp is None:
            raise NotFoundError("Stamp not found")
        if stamp.owner_id != owner.id:
            raise ForbiddenError("You can only add your own stamps")
        await self._collections.add_stamp(collection_id, stamp_id)
        if collection.cover_stamp_id is None:
            collection.cover_stamp_id = stamp_id
        return collection

    async def remove_stamp(
        self, owner: User, collection_id: uuid.UUID, stamp_id: uuid.UUID
    ) -> Collection:
        collection = await self._load_owned(owner, collection_id)
        await self._collections.remove_stamp(collection_id, stamp_id)
        if collection.cover_stamp_id == stamp_id:
            collection.cover_stamp_id = None
        return collection

    # ── reads ───────────────────────────────────────────────────────────
    async def list_for_owner(self, owner: User) -> list[CollectionCard]:
        collections = await self._collections.list_by_owner(owner.id)
        return await self._as_cards(collections)

    async def list_for_user(
        self, viewer: User, username: str
    ) -> tuple[User, list[CollectionCard]]:
        owner = await self._require_visible_profile(viewer, username)
        collections = await self._collections.list_by_owner(owner.id)
        return owner, await self._as_cards(collections)

    async def get_detail(
        self, viewer: User, collection_id: uuid.UUID
    ) -> tuple[Collection, User, list[Stamp]]:
        collection = await self._collections.get(collection_id)
        if collection is None:
            raise NotFoundError("Collection not found")
        owner = await self._users.get(collection.owner_id)
        if owner is None:
            raise NotFoundError("Collection not found")
        await self._assert_can_view(viewer, owner)
        stamps = await self._collections.list_stamps(collection_id)
        return collection, owner, stamps

    # ── internals ───────────────────────────────────────────────────────
    async def _load_owned(
        self, owner: User, collection_id: uuid.UUID
    ) -> Collection:
        collection = await self._collections.get(collection_id)
        if collection is None:
            raise NotFoundError("Collection not found")
        if collection.owner_id != owner.id:
            raise ForbiddenError("This collection is not yours")
        return collection

    async def _as_cards(self, collections: list[Collection]) -> list[CollectionCard]:
        cover_ids = [c.cover_stamp_id for c in collections if c.cover_stamp_id]
        covers = {s.id: s for s in await self._stamps.get_many(cover_ids)}
        cards: list[CollectionCard] = []
        for c in collections:
            count = await self._collections.count_stamps(c.id)
            cards.append((c, covers.get(c.cover_stamp_id), count))
        return cards

    async def _require_visible_profile(self, viewer: User, username: str) -> User:
        owner = await self._users.get_by_username(username.strip().lower())
        if owner is None or owner.status is not UserStatus.active:
            raise NotFoundError("User not found")
        await self._assert_can_view(viewer, owner)
        return owner

    async def _assert_can_view(self, viewer: User, owner: User) -> None:
        if viewer.id == owner.id:
            return
        link = await self._friendships.get_between(viewer.id, owner.id)
        if link is not None and link.status is FriendshipStatus.accepted:
            return
        raise ForbiddenError("Only friends can view these collections")
