import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    api_keys = relationship("ApiKey", back_populates="application", cascade="all, delete-orphan")
    event_types = relationship(
        "EventType", back_populates="application", cascade="all, delete-orphan"
    )
    endpoints = relationship("Endpoint", back_populates="application", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="application", cascade="all, delete-orphan")
