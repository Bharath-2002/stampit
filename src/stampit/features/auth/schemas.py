"""Auth request/response schemas."""

from pydantic import BaseModel

from stampit.features.common.schemas import UserPrivate


class GoogleLoginRequest(BaseModel):
    id_token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPrivate
