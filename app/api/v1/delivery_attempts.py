import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_application
from app.database import get_db
from app.models.delivery_attempt import DeliveryAttempt
from app.models.endpoint import Endpoint
from app.models.message import Message
from app.schemas.delivery_attempt import DeliveryAttemptResponse
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/delivery-attempts", tags=["delivery-attempts"])


@router.get("/by-message/{msg_id}", response_model=list[DeliveryAttemptResponse])
async def list_by_message(
    msg_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    msg = await db.get(Message, msg_id)
    if not msg or msg.application_id != app_id:
        raise HTTPException(status_code=404, detail="Message not found")
    result = await db.execute(
        select(DeliveryAttempt)
        .where(DeliveryAttempt.message_id == msg_id)
        .order_by(DeliveryAttempt.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    return result.scalars().all()


@router.get("/by-endpoint/{ep_id}", response_model=list[DeliveryAttemptResponse])
async def list_by_endpoint(
    ep_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    ep = await db.get(Endpoint, ep_id)
    if not ep or ep.application_id != app_id:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    result = await db.execute(
        select(DeliveryAttempt)
        .where(DeliveryAttempt.endpoint_id == ep_id)
        .order_by(DeliveryAttempt.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    return result.scalars().all()


@router.get("/{attempt_id}", response_model=DeliveryAttemptResponse)
async def get_delivery_attempt(
    attempt_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    attempt = await db.get(DeliveryAttempt, attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Delivery attempt not found")
    # Verify ownership via message
    msg = await db.get(Message, attempt.message_id)
    if not msg or msg.application_id != app_id:
        raise HTTPException(status_code=404, detail="Delivery attempt not found")
    return attempt
