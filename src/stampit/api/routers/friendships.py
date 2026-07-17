"""Friendship endpoints: send/accept/decline requests and list friends."""

import uuid

from fastapi import APIRouter

from stampit.api.deps import ActiveUser, FriendshipsServiceDep
from stampit.features.common.schemas import UserPublic
from stampit.features.friendships.schemas import (
    FollowRequest,
    FriendRequestView,
    FriendshipActionResult,
)

router = APIRouter(prefix="/friends", tags=["friends"])


@router.post("/requests", response_model=FriendshipActionResult)
async def send_request(
    body: FollowRequest, user: ActiveUser, service: FriendshipsServiceDep
) -> FriendshipActionResult:
    friendship = await service.send_request(user, body.user_id)
    return FriendshipActionResult(id=friendship.id, status=friendship.status)


@router.post("/requests/{friendship_id}/accept", response_model=FriendshipActionResult)
async def accept_request(
    friendship_id: uuid.UUID, user: ActiveUser, service: FriendshipsServiceDep
) -> FriendshipActionResult:
    friendship = await service.respond(user, friendship_id, accept=True)
    return FriendshipActionResult(id=friendship.id, status=friendship.status)


@router.post("/requests/{friendship_id}/decline", response_model=FriendshipActionResult)
async def decline_request(
    friendship_id: uuid.UUID, user: ActiveUser, service: FriendshipsServiceDep
) -> FriendshipActionResult:
    friendship = await service.respond(user, friendship_id, accept=False)
    return FriendshipActionResult(id=friendship.id, status=friendship.status)


@router.get("", response_model=list[UserPublic])
async def list_friends(
    user: ActiveUser, service: FriendshipsServiceDep
) -> list[UserPublic]:
    friends = await service.list_friends(user)
    return [UserPublic.model_validate(u) for u in friends]


@router.get("/requests/incoming", response_model=list[FriendRequestView])
async def incoming_requests(
    user: ActiveUser, service: FriendshipsServiceDep
) -> list[FriendRequestView]:
    pairs = await service.list_incoming(user)
    return [
        FriendRequestView(
            id=f.id, user=UserPublic.model_validate(other), created_at=f.created_at
        )
        for f, other in pairs
    ]


@router.get("/requests/outgoing", response_model=list[FriendRequestView])
async def outgoing_requests(
    user: ActiveUser, service: FriendshipsServiceDep
) -> list[FriendRequestView]:
    pairs = await service.list_outgoing(user)
    return [
        FriendRequestView(
            id=f.id, user=UserPublic.model_validate(other), created_at=f.created_at
        )
        for f, other in pairs
    ]
