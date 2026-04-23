import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery_attempt import DeliveryAttempt
from app.models.endpoint import Endpoint
from app.models.message import Message


async def create_message_and_fan_out(
    db: AsyncSession, application_id: uuid.UUID, event_type: str, payload: dict, idempotency_key: str | None = None,
) -> tuple[Message, list[DeliveryAttempt]]:
    """Create a message and fan out delivery attempts to matching endpoints."""
    # Idempotency check
    if idempotency_key:
        existing = await db.execute(
            select(Message).where(
                Message.application_id == application_id,
                Message.idempotency_key == idempotency_key,
            )
        )
        existing_msg = existing.scalar_one_or_none()
        if existing_msg:
            attempts = await db.execute(
                select(DeliveryAttempt).where(DeliveryAttempt.message_id == existing_msg.id)
            )
            return existing_msg, list(attempts.scalars().all())

    message = Message(
        application_id=application_id,
        event_type=event_type,
        payload=payload,
        idempotency_key=idempotency_key,
    )
    db.add(message)
    await db.flush()

    # Find matching active endpoints
    query = select(Endpoint).where(
        Endpoint.application_id == application_id,
        Endpoint.is_active.is_(True),
    )
    result = await db.execute(query)
    endpoints = result.scalars().all()

    attempts = []
    for ep in endpoints:
        # Filter by event type if the endpoint has filters
        if ep.filter_event_types and event_type not in ep.filter_event_types:
            continue

        attempt = DeliveryAttempt(
            message_id=message.id,
            endpoint_id=ep.id,
            status="pending",
            attempt_number=1,
        )
        db.add(attempt)
        attempts.append(attempt)

    await db.flush()
    return message, attempts


async def replay_message(
    db: AsyncSession, message: Message, application_id: uuid.UUID,
) -> list[DeliveryAttempt]:
    """Re-deliver a message to all matching endpoints."""
    query = select(Endpoint).where(
        Endpoint.application_id == application_id,
        Endpoint.is_active.is_(True),
    )
    result = await db.execute(query)
    endpoints = result.scalars().all()

    attempts = []
    for ep in endpoints:
        if ep.filter_event_types and message.event_type not in ep.filter_event_types:
            continue
        attempt = DeliveryAttempt(
            message_id=message.id,
            endpoint_id=ep.id,
            status="pending",
            attempt_number=1,
        )
        db.add(attempt)
        attempts.append(attempt)

    await db.flush()
    return attempts
