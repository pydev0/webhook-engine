from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://webhook:webhook@postgres:5432/webhook_engine"
    SYNC_DATABASE_URL: str = "postgresql://webhook:webhook@postgres:5432/webhook_engine"
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"
    SECRET_KEY: str = "change-me-in-production"
    API_KEY_CACHE_TTL: int = 300

    # Delivery settings
    MAX_RETRIES: int = 5
    DELIVERY_TIMEOUT: int = 30
    CONSECUTIVE_FAILURE_THRESHOLD: int = 5

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
