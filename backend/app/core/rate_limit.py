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


async def enforce_assistant_rate_limit(
    user_id_str: str,
    redis: Redis,
) -> None:
    """Enforce per-user Redis rate limit on AI Assistant analysis requests."""
    settings = get_settings()
    key = f"ainguard:ratelimit:assistant:{user_id_str}"
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, settings.ASSISTANT_RATE_LIMIT_WINDOW_SECONDS)

    if current > settings.ASSISTANT_RATE_LIMIT_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI Assistant rate limit exceeded. Please wait before requesting another analysis.",
        )
