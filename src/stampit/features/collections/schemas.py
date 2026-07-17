"""Collection schemas. Stamp lists are assembled in the API layer with StampOut."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from stampit.features.common.schemas import ApiModel, UserPublic
from stampit.features.stamps.schemas import StampOut


class CreateCollectionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=80)


class UpdateCollectionRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=80)
    cover_stamp_id: uuid.UUID | None = None


class AddStampRequest(BaseModel):
    stamp_id: uuid.UUID


class CollectionSummary(ApiModel):
    id: uuid.UUID
    title: str
    cover_image_url: str | None = None
    stamp_count: int = 0
    created_at: datetime


class CollectionDetail(ApiModel):
    id: uuid.UUID
    title: str
    owner: UserPublic
    cover_stamp_id: uuid.UUID | None = None
    stamp_count: int = 0
    created_at: datetime
    stamps: list[StampOut] = Field(default_factory=list)
