"""Waitlist endpoint: a logged-in user asks to join."""

from fastapi import APIRouter

from stampit.api.deps import CurrentUser, WaitlistServiceDep
from stampit.features.common.schemas import UserPrivate

router = APIRouter(prefix="/waitlist", tags=["waitlist"])


@router.post("/join", response_model=UserPrivate)
async def join_waitlist(user: CurrentUser, service: WaitlistServiceDep) -> UserPrivate:
    updated = await service.join(user)
    return UserPrivate.model_validate(updated)
