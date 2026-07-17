"""Records that a viewer has seen a stamp, so the feed never repeats it."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from stampit.entities.base import Base, uuid_pk


class StampView(Base):
    __tablename__ = "stamp_views"
    __table_args__ = (
        UniqueConstraint("stamp_id", "viewer_id", name="uq_stamp_view"),
    )

    id: Mapped[uuid_pk]
    stamp_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stamps.id", ondelete="CASCADE"), nullable=False
    )
    viewer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    viewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
