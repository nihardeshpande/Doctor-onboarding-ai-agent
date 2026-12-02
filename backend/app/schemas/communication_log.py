from pydantic import BaseModel, ConfigDict


class CommunicationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    doctor_id: str
    status: str
    provider_reference: str | None
    sent_at: str | None
    current_stage: str
    created_at: str
    updated_at: str
