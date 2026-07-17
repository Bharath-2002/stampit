"""Stamp use cases: create (with WebP storage), list own, view one."""

import uuid

from stampit.entities import FriendshipStatus, Stamp, StampVisibility, User
from stampit.features.stamps.schemas import CreateStampRequest
from stampit.services.config import Settings
from stampit.services.errors import ForbiddenError, NotFoundError, ValidationError
from stampit.services.repositories import (
    FriendshipRepository,
    StampRepository,
    UserRepository,
)
from stampit.services.storage import StorageService


class StampsService:
    def __init__(
        self,
        stamps: StampRepository,
        users: UserRepository,
        friendships: FriendshipRepository,
        storage: StorageService,
        settings: Settings,
    ):
        self._stamps = stamps
        self._users = users
        self._friendships = friendships
        self._storage = storage
        self._settings = settings

    async def create(
        self, owner: User, raw: bytes, content_type: str, payload: CreateStampRequest
    ) -> Stamp:
        if not content_type.startswith("image/"):
            raise ValidationError("Stamp image must be an image")

        stamp_id = uuid.uuid4()
        path = f"{owner.id}/{stamp_id}.webp"
        url = await self._storage.store_image(
            self._settings.supabase_stamps_bucket, path, raw, max_dim=1400, quality=82
        )

        pm = payload.postmark
        stamp = Stamp(
            id=stamp_id,
            owner_id=owner.id,
            image_url=url,
            definition=payload.definition,
            description=payload.description,
            visibility=payload.visibility,
            place=pm.place if pm else None,
            lat=pm.lat if pm else None,
            lng=pm.lng if pm else None,
            weather=pm.weather if pm else None,
        )
        return await self._stamps.add(stamp)

    async def list_mine(self, owner: User, *, limit: int = 50, offset: int = 0):
        return await self._stamps.list_by_owner(owner.id, limit=limit, offset=offset)

    async def get_for_viewer(
        self, viewer: User, stamp_id: uuid.UUID
    ) -> tuple[Stamp, User]:
        stamp = await self._stamps.get(stamp_id)
        if stamp is None:
            raise NotFoundError("Stamp not found")
        await self._assert_can_view(viewer, stamp)
        owner = await self._users.get(stamp.owner_id)
        if owner is None:
            raise NotFoundError("Stamp not found")
        return stamp, owner

    async def _assert_can_view(self, viewer: User, stamp: Stamp) -> None:
        if stamp.owner_id == viewer.id:
            return
        if stamp.visibility is StampVisibility.private:
            # Hide existence from everyone but the owner.
            raise NotFoundError("Stamp not found")
        if stamp.visibility is StampVisibility.link:
            return
        # friends-only
        link = await self._friendships.get_between(viewer.id, stamp.owner_id)
        if link is not None and link.status is FriendshipStatus.accepted:
            return
        raise ForbiddenError("This stamp is only visible to friends")
