import hashlib

from fastapi import HTTPException, Request, status
from redis.asyncio import Redis

from app.core.config import get_settings


async def enforce_login_rate_limit(
    request: Request,
    username: str,
    redis: Redis,
) -> str:
    """
    Enforce sliding/fixed window login rate limit in Redis.
    Hashes client host + normalized username with SHA-256 so raw IP addresses are never persisted.
    """
    settings = get_settings()
    client_host = request.client.host if request.client else "local"
    subject_digest = hashlib.sha256(
        f"{client_host}:{username.strip().lower()}".encode("utf-8")
    ).hexdigest()[:32]
    key = f"ainguard:ratelimit:login:{subject_digest}"

    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS)

    if current > settings.LOGIN_RATE_LIMIT_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait before retrying.",
        )
    return key
