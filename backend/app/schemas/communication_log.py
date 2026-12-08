import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CommunicationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    doctor_id: uuid.UUID
    status: str
    provider_reference: str | None
    error_message: str | None
    sent_at: datetime | None
    current_stage: str
    channel: str = "email"
    outcome: str | None = None
    content_or_summary: str | None = None
    created_at: datetime
    updated_at: datetime
