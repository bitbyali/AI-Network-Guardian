import hashlib
import hmac
import secrets
import time
import uuid


def derive_signing_key(raw_agent_token: str) -> bytes:
    """Derive 32-byte SHA-256 HMAC key from one-time raw agent token."""
    return hashlib.sha256(raw_agent_token.encode("utf-8")).digest()


def build_canonical_bytes(timestamp: int, nonce: str, raw_body: bytes) -> bytes:
    """Canonical byte string covered by HMAC-SHA256: '<timestamp>.<nonce>.<raw_body>'."""
    return f"{timestamp}.{nonce}.".encode("utf-8") + raw_body


def build_fresh_hmac_headers(
    server_id: uuid.UUID,
    signing_key: bytes,
    raw_body: bytes,
    *,
    now_ts: int | None = None,
    nonce: str | None = None,
) -> dict[str, str]:
    """
    Generate fresh X-Timestamp, X-Nonce, and X-Signature headers right at HTTP transmission time.
    Ensures buffered retries pass backend +-60s clock-skew and Redis replay checks while
    preserving the original collection `ts` embedded inside `raw_body`.
    """
    ts = now_ts if now_ts is not None else int(time.time())
    nc = nonce if nonce is not None else secrets.token_urlsafe(18)
    canonical = build_canonical_bytes(ts, nc, raw_body)
    signature = hmac.new(signing_key, canonical, hashlib.sha256).hexdigest()

    return {
        "Content-Type": "application/json",
        "X-Server-Id": str(server_id),
        "X-Timestamp": str(ts),
        "X-Nonce": nc,
        "X-Signature": signature,
    }
