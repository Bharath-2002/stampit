"""Reaction entity — one reaction per user per stamp.

Table exists now so the schema is ready; the reaction feature/API ships later.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from stampit.entities.base import Base, str_enum, uuid_pk
from stampit.entities.enums import ReactionType


class Reaction(Base):
    __tablename__ = "reactions"
    __table_args__ = (
        UniqueConstraint("stamp_id", "user_id", name="uq_reaction_per_user"),
    )

    id: Mapped[uuid_pk]
    stamp_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stamps.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[ReactionType] = mapped_column(
        str_enum(ReactionType), default=ReactionType.like, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
