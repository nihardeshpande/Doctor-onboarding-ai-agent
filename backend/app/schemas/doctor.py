"""Doctor schema for the onboarding workflow."""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field, UUID4


class DoctorCreate(BaseModel):
    """Create a new doctor."""
    name: str = Field(..., description="Doctor's full name")
    email: str = Field(..., description="Doctor's email address")
    city: str | None = Field(None, description="Doctor's city")
    specialization: str | None = Field(None, description="Medical specialization")
    registration_status: str = Field("not_registered", description="Registration status")
    opted_out: bool = Field(False, description="Whether the doctor has opted out")


class DoctorRead(BaseModel):
    """Read doctor representation."""
    id: UUID4
    name: str
    email: str
    phone: str | None = None
    city: str | None = None
    specialization: str | None = None
    registration_status: str = "not_registered"
    opted_out: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}