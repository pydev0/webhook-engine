import json
import logging
import random
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.delivery_attempt import DeliveryAttempt
from app.models.endpoint import Endpoint
from app.models.message import Message
from app.utils.crypto import sign_payload
from app.worker.celery_app import celery

logger = logging.getLogger(__name__)

# Sync engine for Celery workers (Celery doesn't support async)
_sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_size=10, max_overflow=5)

# Backoff schedule in seconds: 30s, 2min, 8min, 30min, 1hr
BACKOFF_SCHEDULE = [30, 120, 480, 1800, 3600]


def _get_backoff_delay(attempt_number: int) -> int:
    """Exponential backoff with jitter."""
    idx = min(attempt_number - 1, len(BACKOFF_SCHEDULE) - 1)
    base = BACKOFF_SCHEDULE[idx]
    jitter = random.uniform(0, base * 0.1)
    return int(base + jitter)


@celery.task(bind=True, name="app.worker.tasks.deliver_webhook", max_retries=0)
def deliver_webhook(self, attempt_id: str):
    """Core delivery task: POST webhook payload to endpoint with HMAC signature."""
    with Session(_sync_engine) as db:
        attempt = db.execute(
            select(DeliveryAttempt).where(DeliveryAttempt.id == attempt_id)
        ).scalar_one_or_none()

        if not attempt or attempt.status not in ("pending", "failed"):
            return

        endpoint = db.execute(
            select(Endpoint).where(Endpoint.id == attempt.endpoint_id)
        ).scalar_one_or_none()

        message = db.execute(
            select(Message).where(Message.id == attempt.message_id)
        ).scalar_one_or_none()

        if not endpoint or not message:
            logger.error(f"Missing endpoint or message for attempt {attempt_id}")
            return

        if not endpoint.is_active:
            attempt.status = "dead_letter"
            attempt.error = "Endpoint disabled"
            db.commit()
            return

        # Build payload and sign it
        payload = message.payload
        signature = sign_payload(payload, endpoint.secret)

        headers = {
            "Content-Type": "application/json",
            "Webhook-Id": str(message.id),
            "Webhook-Signature": signature,
            "Webhook-Event-Type": message.event_type,
        }

        try:
            with httpx.Client(timeout=settings.DELIVERY_TIMEOUT) as client:
                response = client.post(
                    endpoint.url,
                    content=json.dumps(payload, separators=(",", ":"), sort_keys=True),
                    headers=headers,
                )

            attempt.response_status_code = response.status_code
            attempt.response_body = response.text[:2000]  # cap stored body

            if 200 <= response.status_code < 300:
                # Success
                attempt.status = "success"
                endpoint.failure_count = 0
                logger.info(f"Delivered {attempt_id} to {endpoint.url} — {response.status_code}")
            else:
                _handle_failure(db, attempt, endpoint, f"HTTP {response.status_code}")

        except httpx.TimeoutException:
            _handle_failure(db, attempt, endpoint, "Timeout")
        except httpx.RequestError as e:
            _handle_failure(db, attempt, endpoint, f"Connection error: {str(e)[:500]}")
        except Exception as e:
            _handle_failure(db, attempt, endpoint, f"Unexpected error: {str(e)[:500]}")

        db.commit()


def _handle_failure(db: Session, attempt: DeliveryAttempt, endpoint: Endpoint, error: str):
    """Handle a failed delivery attempt — schedule retry or dead letter."""
    attempt.error = error
    endpoint.failure_count += 1

    # Auto-disable after consecutive failures
    if endpoint.failure_count >= settings.CONSECUTIVE_FAILURE_THRESHOLD:
        endpoint.is_active = False
        logger.warning(f"Auto-disabled endpoint {endpoint.id} after {endpoint.failure_count} consecutive failures")

    if attempt.attempt_number >= settings.MAX_RETRIES:
        attempt.status = "dead_letter"
        logger.warning(f"Dead-lettered attempt {attempt.id} after {attempt.attempt_number} attempts")
    else:
        delay = _get_backoff_delay(attempt.attempt_number)
        attempt.status = "failed"
        attempt.next_retry_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
        attempt.attempt_number += 1

        # Schedule retry via Celery ETA
        deliver_webhook.apply_async(
            args=[str(attempt.id)],
            eta=attempt.next_retry_at,
        )
        logger.info(
            f"Retry #{attempt.attempt_number} for {attempt.id} in {delay}s"
        )


@celery.task(name="app.worker.tasks.cleanup_stale_attempts")
def cleanup_stale_attempts():
    """Mark stale pending attempts (stuck > 10min) as failed for retry pickup."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
    with Session(_sync_engine) as db:
        db.execute(
            update(DeliveryAttempt)
            .where(
                DeliveryAttempt.status == "pending",
                DeliveryAttempt.created_at < cutoff,
            )
            .values(status="failed", error="Stale — marked for retry")
        )
        db.commit()
