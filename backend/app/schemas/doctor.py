import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DoctorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(None, max_length=50)
    city: str | None = Field(None, max_length=120)
    specialization: str | None = Field(None, max_length=120)
    registration_status: str = Field(default="not_registered", max_length=32)
    opted_out: bool = False


class DoctorUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=50)
    city: str | None = Field(None, max_length=120)
    specialization: str | None = Field(None, max_length=120)
    registration_status: str | None = Field(None, max_length=32)
    opted_out: bool | None = None


class DoctorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    city: str | None
    specialization: str | None
    registration_status: str
    opted_out: bool
    created_at: datetime
    updated_at: datetime
