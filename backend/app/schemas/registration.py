"""Pydantic schemas for registration tracking."""

from pydantic import BaseModel, Field


class RegistrationUpdate(BaseModel):
    """Update a doctor's registration status."""

    registration_status: str = Field(
        ..., description="Must be 'registered' or 'not_registered'"
    )

    model_config = {"extra": "forbid"}