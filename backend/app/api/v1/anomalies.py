import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.anomaly_alert import Anomaly
from app.models.user import User
from app.schemas.anomaly import AnomalyResponse

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("", response_model=list[AnomalyResponse])
async def list_anomalies(
    server_id: uuid.UUID | None = Query(default=None),
    severity: Literal["info", "warning", "critical"] | None = Query(default=None),
    detector_type: Literal["zscore_coldstart", "isolation_forest"] | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[AnomalyResponse]:
    stmt = select(Anomaly)
    if server_id is not None:
        stmt = stmt.where(Anomaly.server_id == server_id)
    if severity is not None:
        stmt = stmt.where(Anomaly.severity == severity)
    if detector_type is not None:
        stmt = stmt.where(Anomaly.detector_type == detector_type)

    stmt = stmt.order_by(Anomaly.detected_at.desc()).limit(limit).offset(offset)
    rows = (await db.execute(stmt)).scalars().all()
    return [AnomalyResponse.model_validate(r) for r in rows]


@router.get("/{anomaly_id}", response_model=AnomalyResponse)
async def get_anomaly(
    anomaly_id: uuid.UUID,
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> AnomalyResponse:
    res = await db.execute(select(Anomaly).where(Anomaly.id == anomaly_id))
    anomaly = res.scalar_one_or_none()
    if anomaly is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anomaly not found")
    return AnomalyResponse.model_validate(anomaly)
