"""Friendship schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from stampit.features.common.schemas import ApiModel, UserPublic


class FollowRequest(BaseModel):
    user_id: uuid.UUID


class FriendRequestView(ApiModel):
    """A pending request. `user` is the other party (sender for incoming,
    recipient for outgoing)."""

    id: uuid.UUID
    user: UserPublic
    created_at: datetime


class FriendshipActionResult(BaseModel):
    id: uuid.UUID
    status: str
