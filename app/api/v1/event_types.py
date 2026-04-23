import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_application
from app.database import get_db
from app.models.event_type import EventType
from app.schemas.event_type import EventTypeCreate, EventTypeResponse, EventTypeUpdate
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/event-types", tags=["event-types"])


@router.post("/", response_model=EventTypeResponse, status_code=status.HTTP_201_CREATED)
async def create_event_type(
    body: EventTypeCreate,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    et = EventType(application_id=app_id, name=body.name, description=body.description)
    db.add(et)
    await db.flush()
    await db.refresh(et)
    return et


@router.get("/", response_model=list[EventTypeResponse])
async def list_event_types(
    app_id: uuid.UUID = Depends(get_current_application),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(EventType)
        .where(EventType.application_id == app_id)
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    return result.scalars().all()


@router.get("/{et_id}", response_model=EventTypeResponse)
async def get_event_type(
    et_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    et = await db.get(EventType, et_id)
    if not et or et.application_id != app_id:
        raise HTTPException(status_code=404, detail="Event type not found")
    return et


@router.patch("/{et_id}", response_model=EventTypeResponse)
async def update_event_type(
    et_id: uuid.UUID,
    body: EventTypeUpdate,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    et = await db.get(EventType, et_id)
    if not et or et.application_id != app_id:
        raise HTTPException(status_code=404, detail="Event type not found")
    if body.description is not None:
        et.description = body.description
    await db.flush()
    await db.refresh(et)
    return et


@router.delete("/{et_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event_type(
    et_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    et = await db.get(EventType, et_id)
    if not et or et.application_id != app_id:
        raise HTTPException(status_code=404, detail="Event type not found")
    await db.delete(et)
