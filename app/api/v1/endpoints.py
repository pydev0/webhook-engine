import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_application
from app.database import get_db
from app.models.delivery_attempt import DeliveryAttempt
from app.models.endpoint import Endpoint
from app.schemas.endpoint import EndpointCreate, EndpointResponse, EndpointStats, EndpointUpdate
from app.utils.crypto import generate_endpoint_secret
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/endpoints", tags=["endpoints"])


@router.post("/", response_model=EndpointResponse, status_code=status.HTTP_201_CREATED)
async def create_endpoint(
    body: EndpointCreate,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    ep = Endpoint(
        application_id=app_id,
        url=str(body.url),
        description=body.description,
        secret=generate_endpoint_secret(),
        filter_event_types=body.filter_event_types,
    )
    db.add(ep)
    await db.flush()
    await db.refresh(ep)
    return ep


@router.get("/", response_model=list[EndpointResponse])
async def list_endpoints(
    app_id: uuid.UUID = Depends(get_current_application),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Endpoint)
        .where(Endpoint.application_id == app_id)
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    return result.scalars().all()


@router.get("/{ep_id}", response_model=EndpointResponse)
async def get_endpoint(
    ep_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    ep = await db.get(Endpoint, ep_id)
    if not ep or ep.application_id != app_id:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    return ep


@router.patch("/{ep_id}", response_model=EndpointResponse)
async def update_endpoint(
    ep_id: uuid.UUID,
    body: EndpointUpdate,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    ep = await db.get(Endpoint, ep_id)
    if not ep or ep.application_id != app_id:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    if body.url is not None:
        ep.url = str(body.url)
    if body.description is not None:
        ep.description = body.description
    if body.filter_event_types is not None:
        ep.filter_event_types = body.filter_event_types
    await db.flush()
    await db.refresh(ep)
    return ep


@router.delete("/{ep_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_endpoint(
    ep_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    ep = await db.get(Endpoint, ep_id)
    if not ep or ep.application_id != app_id:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    await db.delete(ep)


@router.post("/{ep_id}/recover", response_model=EndpointResponse)
async def recover_endpoint(
    ep_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    ep = await db.get(Endpoint, ep_id)
    if not ep or ep.application_id != app_id:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    ep.is_active = True
    ep.failure_count = 0
    await db.flush()
    await db.refresh(ep)
    return ep


@router.get("/{ep_id}/stats", response_model=EndpointStats)
async def get_endpoint_stats(
    ep_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    ep = await db.get(Endpoint, ep_id)
    if not ep or ep.application_id != app_id:
        raise HTTPException(status_code=404, detail="Endpoint not found")

    result = await db.execute(
        select(
            func.count(DeliveryAttempt.id).label("total"),
            func.count(DeliveryAttempt.id).filter(DeliveryAttempt.status == "success").label("successful"),
            func.count(DeliveryAttempt.id).filter(DeliveryAttempt.status == "failed").label("failed"),
            func.count(DeliveryAttempt.id).filter(DeliveryAttempt.status == "pending").label("pending"),
            func.count(DeliveryAttempt.id).filter(DeliveryAttempt.status == "dead_letter").label("dead_letter"),
        ).where(DeliveryAttempt.endpoint_id == ep_id)
    )
    row = result.one()
    total = row.total or 0
    successful = row.successful or 0
    return EndpointStats(
        total_attempts=total,
        successful=successful,
        failed=row.failed or 0,
        pending=row.pending or 0,
        dead_letter=row.dead_letter or 0,
        success_rate=round(successful / total * 100, 2) if total > 0 else 0.0,
    )
