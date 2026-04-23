from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.v1 import router as v1_router

app = FastAPI(
    title="Webhook Engine",
    description="Production-grade Webhook Delivery Service",
    version="0.1.0",
)

app.include_router(v1_router)


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})
