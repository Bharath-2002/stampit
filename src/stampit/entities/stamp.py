"""Stamp entity — a posted, filtered photo laid out as a postage stamp.

`definition` holds the editable stamp JSON (template, photo transform, filter,
text layers) in normalized coordinates so it re-renders at any resolution.
`image_url` is the baked WebP render shown in feeds and collections.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from stampit.entities.base import Base, TimestampMixin, str_enum, uuid_pk
from stampit.entities.enums import StampVisibility


class Stamp(Base, TimestampMixin):
    __tablename__ = "stamps"

    id: Mapped[uuid_pk]
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )

    image_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    thumbnail_url: Mapped[str | None] = mapped_column(String(1024))
    definition: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    description: Mapped[str | None] = mapped_column(Text)

    visibility: Mapped[StampVisibility] = mapped_column(
        str_enum(StampVisibility), default=StampVisibility.friends, nullable=False
    )

    # Postmark metadata (date == created_at). All optional.
    place: Mapped[str | None] = mapped_column(String(160))
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    weather: Mapped[str | None] = mapped_column(String(80))

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
