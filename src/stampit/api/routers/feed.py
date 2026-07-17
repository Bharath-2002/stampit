"""Feed endpoints: the next unseen friend stamps, and marking them seen."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from stampit.api.deps import ActiveUser, FeedServiceDep
from stampit.features.feed.schemas import FeedResponse, MarkSeenResponse
from stampit.features.stamps.schemas import StampOut

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("/next", response_model=FeedResponse)
async def next_stamps(
    user: ActiveUser,
    service: FeedServiceDep,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> FeedResponse:
    pairs, remaining = await service.get_next(user, limit=limit)
    return FeedResponse(
        stamps=[StampOut.from_entity(s, owner) for s, owner in pairs],
        remaining=remaining,
        all_done=remaining == 0,
    )


@router.post("/{stamp_id}/seen", response_model=MarkSeenResponse)
async def mark_seen(
    stamp_id: uuid.UUID, user: ActiveUser, service: FeedServiceDep
) -> MarkSeenResponse:
    remaining = await service.mark_seen(user, stamp_id)
    return MarkSeenResponse(remaining=remaining, all_done=remaining == 0)
