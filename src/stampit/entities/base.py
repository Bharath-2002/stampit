"""Declarative base, shared column types, and mixins for all ORM models."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Annotated

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Root declarative base. All entities inherit from this."""


# Reusable primary key: server-independent UUID generated in Python.
uuid_pk = Annotated[
    uuid.UUID, mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
]


def str_enum(enum_cls: type[Enum]) -> SAEnum:
    """Store an Enum as its VARCHAR *value* (not the member name) with a CHECK
    constraint. Cheaper to evolve than native Postgres enums."""
    return SAEnum(
        enum_cls,
        native_enum=False,
        length=20,
        values_callable=lambda e: [m.value for m in e],
    )


class TimestampMixin:
    """created_at / updated_at maintained by the database."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
