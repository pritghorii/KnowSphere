from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from database.connection import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        index=True
    )

    target_user_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True
    )

    method: Mapped[str] = mapped_column(
        String(10)
    )

    endpoint: Mapped[str] = mapped_column(
        String(255),
        index=True
    )

    status_code: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    duration_ms: Mapped[int] = mapped_column(
        Integer
    )

    response_completed: Mapped[bool] = mapped_column(
        Boolean
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True
    )