"""Stamp schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from stampit.entities import StampVisibility
from stampit.features.common.schemas import ApiModel, UserPublic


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
