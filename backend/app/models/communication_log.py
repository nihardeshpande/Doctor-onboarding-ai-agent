from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, Uuid, ForeignKey, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class CommunicationLog(Base):
    __tablename__ = "communication_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("doctors.id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    provider_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    current_stage: Mapped[str] = mapped_column(String(64), nullable=False, default="email_sent")
    # Phase 5 — voice interactions store the same log row shape as email.
    channel: Mapped[str] = mapped_column(
        String(16), nullable=False, default="email", server_default="email"
    )
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content_or_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="communication_logs")

    __table_args__ = (
        Index("ix_communication_logs_doctor_id_status_stage", "doctor_id", "status", "current_stage"),
    )
