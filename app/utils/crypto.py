import hashlib
import hmac
import json
import secrets
import time


def generate_api_key() -> tuple[str, str, str]:
    """Generate an API key, returning (raw_key, prefix, hashed_key)."""
    raw_key = secrets.token_urlsafe(32)
    prefix = raw_key[:8]
    hashed_key = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, prefix, hashed_key


def verify_api_key(raw_key: str, hashed_key: str) -> bool:
    candidate = hashlib.sha256(raw_key.encode()).hexdigest()
    return hmac.compare_digest(candidate, hashed_key)


def generate_endpoint_secret() -> str:
    return "whsec_" + secrets.token_urlsafe(32)


def sign_payload(payload: dict, secret: str, timestamp: int | None = None) -> str:
    """Create HMAC-SHA256 signature for webhook payload (Stripe-style)."""
    ts = timestamp or int(time.time())
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    signed_content = f"{ts}.{body}"
    signature = hmac.new(
        secret.encode(), signed_content.encode(), hashlib.sha256
    ).hexdigest()
    return f"t={ts},v1={signature}"
