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
from stampit.features.waitlist.service import WaitlistService
from stampit.services.config import Settings, get_settings
from stampit.services.database import get_sessionmaker
from stampit.services.email import EmailSender, build_email_sender
from stampit.services.errors import ForbiddenError, UnauthorizedError
from stampit.services.google_oauth import GoogleOAuthService
from stampit.services.repositories import UserRepository
from stampit.services.security import decode_access_token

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


UserRepoDep = Annotated[UserRepository, Depends(get_user_repo)]


# ── infrastructure services ──────────────────────────────────────────────
def get_google_oauth(settings: SettingsDep) -> GoogleOAuthService:
    return GoogleOAuthService(settings)


def get_email_sender(settings: SettingsDep) -> EmailSender:
    return build_email_sender(settings)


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


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
WaitlistServiceDep = Annotated[WaitlistService, Depends(get_waitlist_service)]
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]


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


def require_active_user(user: CurrentUser) -> User:
    if user.status is not UserStatus.active:
        raise ForbiddenError("Finish setting up your profile first")
    return user


def require_admin(user: CurrentUser) -> User:
    if user.role is not UserRole.admin:
        raise ForbiddenError("Admin access required")
    return user


ActiveUser = Annotated[User, Depends(require_active_user)]
AdminUser = Annotated[User, Depends(require_admin)]
