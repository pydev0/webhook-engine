from fastapi import APIRouter

from app.api.v1 import applications, api_keys, event_types, endpoints, messages, delivery_attempts

router = APIRouter(prefix="/api/v1")
router.include_router(applications.router)
router.include_router(api_keys.router)
router.include_router(event_types.router)
router.include_router(endpoints.router)
router.include_router(messages.router)
router.include_router(delivery_attempts.router)
