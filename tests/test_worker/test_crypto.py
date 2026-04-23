import hashlib
import hmac
import json

from app.utils.crypto import generate_api_key, generate_endpoint_secret, sign_payload, verify_api_key


def test_generate_api_key():
    raw_key, prefix, hashed_key = generate_api_key()
    assert len(prefix) == 8
    assert prefix == raw_key[:8]
    assert hashed_key == hashlib.sha256(raw_key.encode()).hexdigest()


def test_verify_api_key():
    raw_key, _, hashed_key = generate_api_key()
    assert verify_api_key(raw_key, hashed_key) is True
    assert verify_api_key("wrong-key", hashed_key) is False


def test_generate_endpoint_secret():
    secret = generate_endpoint_secret()
    assert secret.startswith("whsec_")
    assert len(secret) > 10


def test_sign_payload():
    payload = {"event": "test", "data": {"id": 1}}
    secret = "whsec_testsecret"
    signature = sign_payload(payload, secret, timestamp=1700000000)

    assert signature.startswith("t=1700000000,v1=")

    # Verify the signature manually
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    signed_content = f"1700000000.{body}"
    expected = hmac.new(secret.encode(), signed_content.encode(), hashlib.sha256).hexdigest()
    assert signature == f"t=1700000000,v1={expected}"


def test_sign_payload_deterministic():
    payload = {"b": 2, "a": 1}
    secret = "secret"
    sig1 = sign_payload(payload, secret, timestamp=100)
    sig2 = sign_payload(payload, secret, timestamp=100)
    assert sig1 == sig2
