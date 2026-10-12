"""Social models: Rating."""

from __future__ import annotations

import uuid

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from .mixins import CreatedAtMixin, UpdatedAtMixin


class Rating(CreatedAtMixin, UpdatedAtMixin, Base):
    __tablename__ = "ratings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    song_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("songs.id"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)

    song: Mapped["Song"] = relationship(back_populates="ratings")
    user: Mapped["User"] = relationship()

    __table_args__ = (
        UniqueConstraint("song_id", "user_id"),
        CheckConstraint("score >= 1 AND score <= 5", name="score_range"),
    )
