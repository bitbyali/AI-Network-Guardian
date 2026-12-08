import asyncio
import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from redis.asyncio import Redis

from app.api.deps import require_roles
from app.core.config import get_settings
from app.db.session import get_redis
from app.models.user import User

router = APIRouter(prefix="/stream", tags=["stream"])


@router.get("/events")
async def stream_live_events(
    request: Request,
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    redis: Redis = Depends(get_redis),
) -> StreamingResponse:
    settings = get_settings()

    async def _event_generator() -> AsyncGenerator[str, None]:
        pubsub = redis.pubsub()
        await pubsub.subscribe(settings.REDIS_SSE_CHANNEL)
        try:
            yield ": connected\n\n"
            while True:
                if await request.is_disconnected():
                    break
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15.0)
                if msg and msg.get("data"):
                    raw_data = str(msg["data"])
                    sse_event = "telemetry"
                    try:
                        parsed = json.loads(raw_data)
                        if str(parsed.get("event", "")).startswith("alert."):
                            sse_event = "alert"
                    except ValueError:
                        pass
                    yield f"event: {sse_event}\ndata: {raw_data}\n\n"
                else:
                    yield ": keepalive\n\n"
                    await asyncio.sleep(0.25)
        finally:
            await pubsub.unsubscribe(settings.REDIS_SSE_CHANNEL)
            await pubsub.aclose()

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
