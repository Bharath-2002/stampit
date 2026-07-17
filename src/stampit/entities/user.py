"""User account entity."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from stampit.entities.base import Base, TimestampMixin, str_enum, uuid_pk
from stampit.entities.enums import UserRole, UserStatus


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid_pk]
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    google_sub: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    role: Mapped[UserRole] = mapped_column(
        str_enum(UserRole), default=UserRole.user, nullable=False
    )
    status: Mapped[UserStatus] = mapped_column(
        str_enum(UserStatus), default=UserStatus.new, nullable=False
    )

    # Set during profile completion (must be unique when present).
    username: Mapped[str | None] = mapped_column(
        String(30), unique=True, index=True, nullable=True
    )
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Lifecycle timestamps.
    waitlisted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
