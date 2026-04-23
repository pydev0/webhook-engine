import json
import uuid

import redis.asyncio as aioredis
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.api_key import ApiKey
from app.utils.crypto import verify_api_key

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


async def get_current_application(
    authorization: str = Header(...),
    db: AsyncSession = Depends(get_db),
    cache: aioredis.Redis = Depends(get_redis),
) -> uuid.UUID:
    """Authenticate via Bearer API key. Returns the application_id."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth header")

    raw_key = authorization[7:]
    if len(raw_key) < 8:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    prefix = raw_key[:8]

    # Check Redis cache first
    cache_key = f"apikey:{prefix}"
    cached = await cache.get(cache_key)
    if cached:
        data = json.loads(cached)
        if verify_api_key(raw_key, data["hashed_key"]):
            return uuid.UUID(data["application_id"])
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    # DB lookup by prefix
    result = await db.execute(
        select(ApiKey).where(ApiKey.prefix == prefix, ApiKey.is_active.is_(True))
    )
    api_key = result.scalar_one_or_none()
    if not api_key or not verify_api_key(raw_key, api_key.hashed_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    # Cache for future lookups
    await cache.setex(
        cache_key,
        settings.API_KEY_CACHE_TTL,
        json.dumps({"hashed_key": api_key.hashed_key, "application_id": str(api_key.application_id)}),
    )

    return api_key.application_id
