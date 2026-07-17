"""Stamp schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

from stampit.entities import StampVisibility
from stampit.features.common.schemas import ApiModel, UserPublic

if TYPE_CHECKING:
    from stampit.entities import Stamp, User


class Postmark(BaseModel):
    place: str | None = None
    lat: float | None = None
    lng: float | None = None
    weather: str | None = None


class CreateStampRequest(BaseModel):
    """Sent as a JSON string in the multipart `data` field alongside the image."""

    definition: dict = Field(default_factory=dict)
    description: str | None = Field(default=None, max_length=2000)
    visibility: StampVisibility = StampVisibility.friends
    postmark: Postmark | None = None


class StampOut(ApiModel):
    id: uuid.UUID
    owner: UserPublic
    image_url: str
    thumbnail_url: str | None = None
    definition: dict
    description: str | None = None
    visibility: StampVisibility
    place: str | None = None
    lat: float | None = None
    lng: float | None = None
    weather: str | None = None
    created_at: datetime

    @classmethod
    def from_entity(cls, stamp: Stamp, owner: User) -> StampOut:
        return cls(
            id=stamp.id,
            owner=UserPublic.model_validate(owner),
            image_url=stamp.image_url,
            thumbnail_url=stamp.thumbnail_url,
            definition=stamp.definition,
            description=stamp.description,
            visibility=stamp.visibility,
            place=stamp.place,
            lat=stamp.lat,
            lng=stamp.lng,
            weather=stamp.weather,
            created_at=stamp.created_at,
        )
