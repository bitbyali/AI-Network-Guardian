import json
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.db.session import get_db, get_redis
from app.models.anomaly_alert import Alert
from app.models.user import User
from app.schemas.alert import AlertResponse

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    server_id: uuid.UUID | None = Query(default=None),
    alert_status: Literal["open", "acknowledged", "resolved"] | None = Query(
        default=None, alias="status"
    ),
    severity: Literal["info", "warning", "critical"] | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[AlertResponse]:
    stmt = select(Alert)
    if server_id is not None:
        stmt = stmt.where(Alert.server_id == server_id)
    if alert_status is not None:
        stmt = stmt.where(Alert.status == alert_status)
    if severity is not None:
        stmt = stmt.where(Alert.severity == severity)

    stmt = stmt.order_by(Alert.last_triggered_at.desc()).limit(limit).offset(offset)
    rows = (await db.execute(stmt)).scalars().all()
    return [AlertResponse.model_validate(r) for r in rows]


@router.patch("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "operator")),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> AlertResponse:
    settings = get_settings()
    res = await db.execute(select(Alert).where(Alert.id == alert_id).with_for_update())
    alert = res.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    if alert.status == "resolved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot acknowledge an already resolved alert",
        )

    alert.status = "acknowledged"
    alert.acknowledged_by = current_user.id

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="alert.acknowledged",
        target_type="alert",
        target_id=str(alert.id),
        details={"server_id": str(alert.server_id), "severity": alert.severity},
    )
    await db.commit()
    await db.refresh(alert)

    await redis.publish(
        settings.REDIS_SSE_CHANNEL,
        json.dumps(
            {
                "event": "alert.updated",
                "alert_id": str(alert.id),
                "server_id": str(alert.server_id),
                "status": alert.status,
                "severity": alert.severity,
            }
        ),
    )
    return AlertResponse.model_validate(alert)


@router.patch("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "operator")),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> AlertResponse:
    settings = get_settings()
    res = await db.execute(select(Alert).where(Alert.id == alert_id).with_for_update())
    alert = res.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    alert.status = "resolved"
    alert.resolved_at = datetime.now(timezone.utc)
    if alert.acknowledged_by is None:
        alert.acknowledged_by = current_user.id

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="alert.resolved",
        target_type="alert",
        target_id=str(alert.id),
        details={"server_id": str(alert.server_id), "severity": alert.severity},
    )
    await db.commit()
    await db.refresh(alert)

    await redis.publish(
        settings.REDIS_SSE_CHANNEL,
        json.dumps(
            {
                "event": "alert.updated",
                "alert_id": str(alert.id),
                "server_id": str(alert.server_id),
                "status": alert.status,
                "severity": alert.severity,
            }
        ),
    )
    return AlertResponse.model_validate(alert)
