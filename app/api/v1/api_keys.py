import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_application, get_redis
from app.database import get_db
from app.models.api_key import ApiKey
from app.schemas.api_key import ApiKeyCreate, ApiKeyCreateResponse, ApiKeyResponse
from app.utils.crypto import generate_api_key

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


@router.post("/", response_model=ApiKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    body: ApiKeyCreate,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    raw_key, prefix, hashed_key = generate_api_key()
    api_key = ApiKey(
        application_id=app_id,
        prefix=prefix,
        hashed_key=hashed_key,
        name=body.name,
    )
    db.add(api_key)
    await db.flush()
    await db.refresh(api_key)
    return ApiKeyCreateResponse(
        id=api_key.id,
        prefix=api_key.prefix,
        name=api_key.name,
        is_active=api_key.is_active,
        created_at=api_key.created_at,
        raw_key=raw_key,
    )


@router.get("/", response_model=list[ApiKeyResponse])
async def list_api_keys(
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ApiKey).where(ApiKey.application_id == app_id)
    )
    return result.scalars().all()


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: uuid.UUID,
    app_id: uuid.UUID = Depends(get_current_application),
    db: AsyncSession = Depends(get_db),
    cache=Depends(get_redis),
):
    api_key = await db.get(ApiKey, key_id)
    if not api_key or api_key.application_id != app_id:
        raise HTTPException(status_code=404, detail="API key not found")
    api_key.is_active = False
    # Invalidate cache
    await cache.delete(f"apikey:{api_key.prefix}")
