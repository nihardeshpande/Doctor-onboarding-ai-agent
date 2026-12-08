"""Doctor model for the onboarding workflow."""
import uuid
from sqlalchemy import Column, UUID, String, Boolean, DateTime
from sqlalchemy.sql import func

from app.database.session import Base


class Doctor(Base):
    """Doctor model representing a doctor in the onboarding workflow."""

    __tablename__ = "doctors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    phone = Column(String, nullable=True)
    city = Column(String, nullable=True)
    specialization = Column(String, nullable=True)
    registration_status = Column(String, nullable=False, default="not_registered")
    opted_out = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )