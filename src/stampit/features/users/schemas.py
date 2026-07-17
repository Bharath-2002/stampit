"""Users feature schemas."""

from pydantic import BaseModel, Field

from stampit.features.common.schemas import ApiModel, UserPublic


class CompleteProfileRequest(BaseModel):
    username: str = Field(min_length=3, max_length=20)
    display_name: str | None = Field(default=None, max_length=80)


class UsernameAvailability(ApiModel):
    username: str
    available: bool


class PublicProfile(UserPublic):
    stamp_count: int = 0
    # Relationship to the viewer: self | friends | request_sent |
    # request_received | none
    friendship_status: str = "none"
