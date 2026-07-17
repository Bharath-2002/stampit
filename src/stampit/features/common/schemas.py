"""Base schema + user read-models shared by multiple features."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from stampit.entities import UserRole, UserStatus


class ApiModel(BaseModel):
    """Base for all API schemas. `from_attributes` lets us build from ORM rows."""

    model_config = ConfigDict(from_attributes=True)


class UserPublic(ApiModel):
    """What anyone on the platform may see about a user."""

    id: uuid.UUID
    username: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None


class UserPrivate(UserPublic):
    """The full self-view returned to the authenticated user."""

    email: EmailStr
    role: UserRole
    status: UserStatus
    created_at: datetime
