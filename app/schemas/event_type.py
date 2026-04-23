import uuid
from datetime import datetime

from pydantic import BaseModel


class EventTypeCreate(BaseModel):
    name: str
    description: str | None = None


class EventTypeUpdate(BaseModel):
    description: str | None = None


class EventTypeResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
