"""User profile use cases: complete/edit profile, avatar, search, view profile."""

import uuid
from datetime import UTC, datetime

from stampit.entities import Friendship, FriendshipStatus, User, UserStatus
from stampit.features.users.validation import normalize_username
from stampit.services.config import Settings
from stampit.services.errors import ConflictError, NotFoundError, ValidationError
from stampit.services.repositories import (
    FriendshipRepository,
    StampRepository,
    UserRepository,
)
from stampit.services.storage import StorageService


class UsersService:
    def __init__(
        self,
        users: UserRepository,
        friendships: FriendshipRepository,
        stamps: StampRepository,
        storage: StorageService,
        settings: Settings,
    ):
        self._users = users
        self._friendships = friendships
        self._stamps = stamps
        self._storage = storage
        self._settings = settings

    async def check_username(
        self, raw: str, *, for_user: uuid.UUID
    ) -> tuple[str, bool]:
        username = normalize_username(raw)
        taken = await self._users.username_taken(username, exclude_id=for_user)
        return username, not taken

    async def complete_profile(
        self, user: User, raw_username: str, display_name: str | None
    ) -> User:
        username = normalize_username(raw_username)
        if await self._users.username_taken(username, exclude_id=user.id):
            raise ConflictError("That username is already taken")

        user.username = username
        if display_name is not None:
            user.display_name = display_name.strip() or None

        # First time completing the profile promotes approved -> active.
        if user.status is UserStatus.approved:
            user.status = UserStatus.active
            user.activated_at = datetime.now(UTC)
        return user

    async def set_avatar(self, user: User, raw: bytes, *, content_type: str) -> User:
        if not content_type.startswith("image/"):
            raise ValidationError("Avatar must be an image")
        path = f"{user.id}.webp"
        url = await self._storage.store_image(
            self._settings.supabase_avatars_bucket, path, raw, max_dim=512, quality=80
        )
        # Cache-bust so the CDN serves the new image.
        user.avatar_url = f"{url}?v={int(datetime.now(UTC).timestamp())}"
        return user

    async def search(self, viewer: User, query: str, *, limit: int = 20) -> list[User]:
        query = query.strip()
        if len(query) < 2:
            return []
        return await self._users.search(query, exclude_id=viewer.id, limit=limit)

    async def get_profile(
        self, viewer: User, username: str
    ) -> tuple[User, int, str]:
        target = await self._users.get_by_username(username.strip().lower())
        if target is None or target.status is not UserStatus.active:
            raise NotFoundError("User not found")
        count = await self._stamps.count_by_owner(target.id)
        status = await self._friendship_status(viewer, target)
        return target, count, status

    async def _friendship_status(self, viewer: User, target: User) -> str:
        if viewer.id == target.id:
            return "self"
        link: Friendship | None = await self._friendships.get_between(
            viewer.id, target.id
        )
        if link is None:
            return "none"
        if link.status is FriendshipStatus.accepted:
            return "friends"
        if link.status is FriendshipStatus.pending:
            return (
                "request_sent"
                if link.requester_id == viewer.id
                else "request_received"
            )
        return "none"
