from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.audit import record_audit_log
from app.core.rate_limit import enforce_assistant_rate_limit
from app.db.session import get_db, get_redis
from app.models.server import Server
from app.models.user import User
from app.schemas.assistant import AssistantAnalysisResponse, AssistantAnalyzeRequest
from app.services.assistant_service import analyze_server_telemetry

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/analyze", response_model=AssistantAnalysisResponse)
async def analyze_with_assistant(
    payload: AssistantAnalyzeRequest,
    current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> AssistantAnalysisResponse:
    await enforce_assistant_rate_limit(str(current_user.id), redis)

    srv_res = await db.execute(select(Server).where(Server.id == payload.server_id))
    server = srv_res.scalar_one_or_none()
    if server is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    result = await analyze_server_telemetry(
        db,
        server=server,
        locale=payload.locale,
        focus=payload.focus,
    )

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="assistant.analyzed",
        target_type="server",
        target_id=str(server.id),
        details={
            "opaque_alias": server.opaque_alias,
            "provider": result.provider,
            "locale": payload.locale,
            "focus": payload.focus,
        },
    )
    await db.commit()
    return result
