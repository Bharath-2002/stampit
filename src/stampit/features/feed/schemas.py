"""Feed schemas."""

from stampit.features.common.schemas import ApiModel
from stampit.features.stamps.schemas import StampOut


class FeedResponse(ApiModel):
    stamps: list[StampOut]
    remaining: int
    all_done: bool


class MarkSeenResponse(ApiModel):
    remaining: int
    all_done: bool
