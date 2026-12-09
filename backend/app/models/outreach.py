from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class Outreach(Base):
    """Persisted state of one onboarding workflow run for a doctor."""

    __tablename__ = "outreach"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("doctors.id"), nullable=False, index=True
    )
    current_stage: Mapped[str] = mapped_column(
        String(64), nullable=False, default="started", index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", index=True
    )
    email_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending"
    )
    call_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending"
    )
    call_outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    registration_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    errors: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
