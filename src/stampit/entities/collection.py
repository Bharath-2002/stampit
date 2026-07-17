"""Collection entity — an Instagram-highlight-style themed set of stamps."""

import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from stampit.entities.base import Base, TimestampMixin, uuid_pk


class Collection(Base, TimestampMixin):
    __tablename__ = "collections"

    id: Mapped[uuid_pk]
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    # Cover shown on the profile; cleared if that stamp is removed/deleted.
    cover_stamp_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stamps.id", ondelete="SET NULL")
    )
