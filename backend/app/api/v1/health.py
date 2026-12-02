from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db, get_redis

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> dict[str, str]:
    try:
        await db.execute(text("SELECT 1"))
        pong = await redis.ping()
        if not pong:
            raise RuntimeError("Redis ping returned falsy response")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Upstream datastore unavailable",
        ) from exc

    return {"status": "ok", "database": "ok", "redis": "ok"}
