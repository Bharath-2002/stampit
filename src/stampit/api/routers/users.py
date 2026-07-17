"""User endpoints: profile setup, avatar, search, and public profiles."""

from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile

from stampit.api.deps import ActiveUser, OnboardedUser, UsersServiceDep
from stampit.features.common.schemas import UserPrivate, UserPublic
from stampit.features.users.schemas import (
    CompleteProfileRequest,
    PublicProfile,
    UsernameAvailability,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/username-available", response_model=UsernameAvailability)
async def username_available(
    user: OnboardedUser, service: UsersServiceDep, username: str = Query(min_length=1)
) -> UsernameAvailability:
    normalized, available = await service.check_username(username, for_user=user.id)
    return UsernameAvailability(username=normalized, available=available)


@router.post("/me/profile", response_model=UserPrivate)
async def complete_profile(
    body: CompleteProfileRequest, user: OnboardedUser, service: UsersServiceDep
) -> UserPrivate:
    updated = await service.complete_profile(user, body.username, body.display_name)
    return UserPrivate.model_validate(updated)


@router.post("/me/avatar", response_model=UserPrivate)
async def set_avatar(
    user: OnboardedUser,
    service: UsersServiceDep,
    file: Annotated[UploadFile, File()],
) -> UserPrivate:
    raw = await file.read()
    updated = await service.set_avatar(
        user, raw, content_type=file.content_type or "application/octet-stream"
    )
    return UserPrivate.model_validate(updated)


@router.get("/search", response_model=list[UserPublic])
async def search_users(
    user: ActiveUser, service: UsersServiceDep, q: str = Query(min_length=2)
) -> list[UserPublic]:
    results = await service.search(user, q)
    return [UserPublic.model_validate(u) for u in results]


@router.get("/{username}", response_model=PublicProfile)
async def get_profile(
    username: str, user: ActiveUser, service: UsersServiceDep
) -> PublicProfile:
    target, stamp_count, status = await service.get_profile(user, username)
    return PublicProfile(
        id=target.id,
        username=target.username,
        display_name=target.display_name,
        avatar_url=target.avatar_url,
        stamp_count=stamp_count,
        friendship_status=status,
    )
