import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class OutreachRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    doctor_id: uuid.UUID
    current_stage: str
    status: str
    email_status: str
    call_status: str
    call_outcome: str | None
    registration_status: str | None
    errors: list[dict[str, Any]]
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
