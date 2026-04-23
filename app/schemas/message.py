import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class MessageCreate(BaseModel):
    event_type: str
    payload: dict[str, Any]
    idempotency_key: str | None = None


class MessageResponse(BaseModel):
    id: uuid.UUID
    event_type: str
    payload: dict[str, Any]
    idempotency_key: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
