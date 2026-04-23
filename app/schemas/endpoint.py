import uuid
from datetime import datetime

from pydantic import BaseModel, HttpUrl


class EndpointCreate(BaseModel):
    url: HttpUrl
    description: str | None = None
    filter_event_types: list[str] | None = None


class EndpointUpdate(BaseModel):
    url: HttpUrl | None = None
    description: str | None = None
    filter_event_types: list[str] | None = None


class EndpointResponse(BaseModel):
    id: uuid.UUID
    url: str
    description: str | None
    is_active: bool
    filter_event_types: list[str] | None
    failure_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EndpointStats(BaseModel):
    total_attempts: int
    successful: int
    failed: int
    pending: int
    dead_letter: int
    success_rate: float
