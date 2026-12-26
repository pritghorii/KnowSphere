from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.database.models.base import Base

if TYPE_CHECKING:
    from backend.src.database.models.auth.user_models import User


class DocumentRecord(Base):
    __tablename__ = "documents"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "file_hash",
            name="uq_documents_user_hash"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    file_name: Mapped[str] = mapped_column(String(255))

    stored_filename: Mapped[str] = mapped_column(
        String(255)
    )

    file_hash: Mapped[str] = mapped_column(String(64))
    file_size: Mapped[int] = mapped_column(Integer)

    chunk_count: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="processing"
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user: Mapped[User | None] = relationship(
        back_populates="documents"
    )
