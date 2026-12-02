import hashlib
import hmac
import re
import time
import uuid

from fastapi import Depends, Header, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import decrypt_agent_signing_key
from app.db.session import get_db, get_redis
from app.models.server import Server

_NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def build_hmac_canonical_bytes(timestamp: int, nonce: str, raw_body: bytes) -> bytes:
    """Canonical byte sequence signed by monitoring agents: '<timestamp>.<nonce>.<body>'."""
    prefix = f"{timestamp}.{nonce}.".encode("utf-8")
    return prefix + raw_body


async def verify_agent_hmac_request(
    request: Request,
    x_server_id: uuid.UUID = Header(..., alias="X-Server-Id"),
    x_timestamp: int = Header(..., alias="X-Timestamp"),
    x_nonce: str = Header(..., alias="X-Nonce"),
    x_signature: str = Header(..., alias="X-Signature"),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> tuple[Server, bytes]:
    """
    Authenticate agent telemetry ingestion strictly via HMAC-SHA256 + +-60s timestamp + Redis nonce.
    Exempt from cookie/CSRF auth by design.
    """
    settings = get_settings()

    if not _NONCE_RE.match(x_nonce):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid nonce format",
        )
    if not _HEX64_RE.match(x_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid signature format",
        )

    now_ts = int(time.time())
    if abs(now_ts - x_timestamp) > settings.HMAC_MAX_SKEW_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Request timestamp outside allowed clock skew window",
        )

    result = await db.execute(select(Server).where(Server.id == x_server_id))
    server = result.scalar_one_or_none()
    if server is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid agent credentials",
        )

    raw_body = await request.body()
    signing_key = decrypt_agent_signing_key(server.secret_key_hash_enc)
    canonical = build_hmac_canonical_bytes(x_timestamp, x_nonce, raw_body)
    expected_sig = hmac.new(signing_key, canonical, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected_sig, x_signature.lower()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="HMAC signature verification failed",
        )

    # Record nonce only AFTER cryptographic signature passes to prevent unauthenticated cache pollution
    nonce_key = f"ainguard:nonce:{server.id}:{x_nonce}"
    was_set = await redis.set(
        nonce_key,
        "1",
        nx=True,
        ex=settings.HMAC_NONCE_TTL_SECONDS,
    )
    if not was_set:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Replay attack detected: nonce already used",
        )

    return server, raw_body
