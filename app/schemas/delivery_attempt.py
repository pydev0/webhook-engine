import uuid
from datetime import datetime

from pydantic import BaseModel


class DeliveryAttemptResponse(BaseModel):
    id: uuid.UUID
    message_id: uuid.UUID
    endpoint_id: uuid.UUID
    status: str
    attempt_number: int
    response_status_code: int | None
    response_body: str | None
    error: str | None
    next_retry_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
