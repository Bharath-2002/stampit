"""Dependency-injection wiring for the API layer.

Everything the routers need is assembled here: a request-scoped DB session with
unit-of-work commit, repositories, infrastructure services, feature services,
and the authenticated-user gates.
"""

import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from stampit.entities import User, UserRole, UserStatus
from stampit.features.admin.service import AdminService
from stampit.features.auth.service import AuthService
from stampit.features.collections.service import CollectionsService
from stampit.features.feed.service import FeedService
from stampit.features.friendships.service import FriendshipsService
from stampit.features.stamps.service import StampsService
from stampit.features.users.service import UsersService
from stampit.features.waitlist.service import WaitlistService
from stampit.services.config import Settings, get_settings
from stampit.services.database import get_sessionmaker
from stampit.services.email import EmailSender, build_email_sender
from stampit.services.errors import ForbiddenError, UnauthorizedError
from stampit.services.google_oauth import GoogleOAuthService
from stampit.services.repositories import (
    CollectionRepository,
    FeedRepository,
    FriendshipRepository,
    StampRepository,
    UserRepository,
)
from stampit.services.security import decode_access_token
from stampit.services.storage import StorageService

# ── settings ────────────────────────────────────────────────────────────
SettingsDep = Annotated[Settings, Depends(get_settings)]


# ── database session (unit of work) ──────────────────────────────────────
async def get_session(settings: SettingsDep) -> AsyncIterator[AsyncSession]:
    maker = get_sessionmaker(settings)
    async with maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


SessionDep = Annotated[AsyncSession, Depends(get_session)]


# ── repositories ─────────────────────────────────────────────────────────
def get_user_repo(session: SessionDep) -> UserRepository:
    return UserRepository(session)


def get_friendship_repo(session: SessionDep) -> FriendshipRepository:
    return FriendshipRepository(session)


def get_stamp_repo(session: SessionDep) -> StampRepository:
    return StampRepository(session)


def get_collection_repo(session: SessionDep) -> CollectionRepository:
    return CollectionRepository(session)


def get_feed_repo(session: SessionDep) -> FeedRepository:
    return FeedRepository(session)


UserRepoDep = Annotated[UserRepository, Depends(get_user_repo)]
FriendshipRepoDep = Annotated[FriendshipRepository, Depends(get_friendship_repo)]
StampRepoDep = Annotated[StampRepository, Depends(get_stamp_repo)]
CollectionRepoDep = Annotated[CollectionRepository, Depends(get_collection_repo)]
FeedRepoDep = Annotated[FeedRepository, Depends(get_feed_repo)]


# ── infrastructure services ──────────────────────────────────────────────
def get_google_oauth(settings: SettingsDep) -> GoogleOAuthService:
    return GoogleOAuthService(settings)


def get_email_sender(settings: SettingsDep) -> EmailSender:
    return build_email_sender(settings)


def get_storage(settings: SettingsDep) -> StorageService:
    return StorageService(settings)


StorageDep = Annotated[StorageService, Depends(get_storage)]


# ── feature services ─────────────────────────────────────────────────────
def get_auth_service(
    users: UserRepoDep,
    google: Annotated[GoogleOAuthService, Depends(get_google_oauth)],
    settings: SettingsDep,
) -> AuthService:
    return AuthService(users, google, settings)


def get_waitlist_service() -> WaitlistService:
    return WaitlistService()


def get_admin_service(
    users: UserRepoDep,
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
    settings: SettingsDep,
) -> AdminService:
    return AdminService(users, email_sender, settings)


def get_users_service(
    users: UserRepoDep,
    friendships: FriendshipRepoDep,
    stamps: StampRepoDep,
    storage: StorageDep,
    settings: SettingsDep,
) -> UsersService:
    return UsersService(users, friendships, stamps, storage, settings)


def get_friendships_service(
    friendships: FriendshipRepoDep, users: UserRepoDep
) -> FriendshipsService:
    return FriendshipsService(friendships, users)


def get_stamps_service(
    stamps: StampRepoDep,
    users: UserRepoDep,
    friendships: FriendshipRepoDep,
    storage: StorageDep,
    settings: SettingsDep,
) -> StampsService:
    return StampsService(stamps, users, friendships, storage, settings)


def get_collections_service(
    collections: CollectionRepoDep,
    stamps: StampRepoDep,
    friendships: FriendshipRepoDep,
    users: UserRepoDep,
) -> CollectionsService:
    return CollectionsService(collections, stamps, friendships, users)


def get_feed_service(
    feed: FeedRepoDep,
    friendships: FriendshipRepoDep,
    stamps: StampRepoDep,
    users: UserRepoDep,
) -> FeedService:
    return FeedService(feed, friendships, stamps, users)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
WaitlistServiceDep = Annotated[WaitlistService, Depends(get_waitlist_service)]
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]
UsersServiceDep = Annotated[UsersService, Depends(get_users_service)]
FriendshipsServiceDep = Annotated[
    FriendshipsService, Depends(get_friendships_service)
]
StampsServiceDep = Annotated[StampsService, Depends(get_stamps_service)]
CollectionsServiceDep = Annotated[
    CollectionsService, Depends(get_collections_service)
]
FeedServiceDep = Annotated[FeedService, Depends(get_feed_service)]


# ── authenticated user + gates ───────────────────────────────────────────
_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: SessionDep,
    settings: SettingsDep,
) -> User:
    if credentials is None:
        raise UnauthorizedError("Missing bearer token")
    subject = decode_access_token(settings, credentials.credentials)
    try:
        user_id = uuid.UUID(subject)
    except ValueError as exc:
        raise UnauthorizedError("Invalid token subject") from exc
    user = await UserRepository(session).get(user_id)
    if user is None:
        raise UnauthorizedError("User no longer exists")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_onboarded_user(user: CurrentUser) -> User:
    """Approved (may set up profile) or already active."""
    if user.status not in (UserStatus.approved, UserStatus.active):
        raise ForbiddenError("You need to be approved to set up a profile")
    return user


def require_active_user(user: CurrentUser) -> User:
    if user.status is not UserStatus.active:
        raise ForbiddenError("Finish setting up your profile first")
    return user


def require_admin(user: CurrentUser) -> User:
    if user.role is not UserRole.admin:
        raise ForbiddenError("Admin access required")
    return user


OnboardedUser = Annotated[User, Depends(require_onboarded_user)]
ActiveUser = Annotated[User, Depends(require_active_user)]
AdminUser = Annotated[User, Depends(require_admin)]
