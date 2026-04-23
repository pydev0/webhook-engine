import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_application
from app.database import get_db
from app.models.message import Message
from app.schemas.delivery_attempt import DeliveryAttemptResponse
from app.schemas.message import MessageCreate, MessageResponse
from app.services.message_service import create_message_and_fan_out, replay_message
from app.utils.pagination import PaginationParams
from app.worker.tasks import deliver_webhook

router = APIRouter(prefix="/messages", tags=["messages"])


@router.post("/", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_message(
    body: MessageCreate,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    message, attempts = await create_message_and_fan_out(
        db, app_id, body.event_type, body.payload, body.idempotency_key
    )
    await db.commit()

    # Dispatch Celery tasks for each attempt
    for attempt in attempts:
        deliver_webhook.delay(str(attempt.id))

    return message


@router.get("/", response_model=list[MessageResponse])
async def list_messages(
    app_id: uuid.UUID = Depends(get_current_application),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Message)
        .where(Message.application_id == app_id)
        .order_by(Message.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    return result.scalars().all()


@router.get("/{msg_id}", response_model=MessageResponse)
async def get_message(
    msg_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    msg = await db.get(Message, msg_id)
    if not msg or msg.application_id != app_id:
        raise HTTPException(status_code=404, detail="Message not found")
    return msg


@router.post("/{msg_id}/replay", response_model=list[DeliveryAttemptResponse])
async def replay_message_endpoint(
    msg_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    msg = await db.get(Message, msg_id)
    if not msg or msg.application_id != app_id:
        raise HTTPException(status_code=404, detail="Message not found")

    attempts = await replay_message(db, msg, app_id)
    await db.commit()

    for attempt in attempts:
        deliver_webhook.delay(str(attempt.id))

    return attempts
