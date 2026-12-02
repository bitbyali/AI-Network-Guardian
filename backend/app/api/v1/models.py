import json
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.db.session import get_db, get_redis
from app.models.anomaly_alert import MLModel
from app.models.metric import ServerMetric
from app.models.server import Server
from app.models.user import User
from app.schemas.anomaly import (
    MLModelResponse,
    ServerModelStatusResponse,
    TrainModelAcceptedResponse,
)
from app.worker.ml_worker import get_train_lock_key

router = APIRouter(prefix="/servers", tags=["ml-models"])


@router.get("/{server_id}/models", response_model=ServerModelStatusResponse)
async def get_server_models(
    server_id: uuid.UUID,
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> ServerModelStatusResponse:
    settings = get_settings()
    srv_res = await db.execute(select(Server.id).where(Server.id == server_id))
    if srv_res.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    cnt_res = await db.execute(
        select(func.count()).select_from(ServerMetric).where(ServerMetric.server_id == server_id)
    )
    available_samples = int(cnt_res.scalar_one() or 0)

    models_res = await db.execute(
        select(MLModel)
        .where(MLModel.server_id == server_id)
        .order_by(MLModel.trained_at.desc())
    )
    models = list(models_res.scalars().all())
    active = next((m for m in models if m.is_active), None)

    return ServerModelStatusResponse(
        server_id=server_id,
        detector_mode="isolation_forest" if active is not None else "zscore_coldstart",
        available_samples=available_samples,
        min_train_samples=settings.ML_MIN_TRAIN_SAMPLES,
        ready_for_training=available_samples >= settings.ML_MIN_TRAIN_SAMPLES,
        active_model=MLModelResponse.model_validate(active) if active else None,
        models=[MLModelResponse.model_validate(m) for m in models],
    )


@router.post(
    "/{server_id}/models/train",
    response_model=TrainModelAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def request_server_model_training(
    server_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "operator")),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> TrainModelAcceptedResponse:
    settings = get_settings()

    srv_res = await db.execute(select(Server.id).where(Server.id == server_id))
    if srv_res.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    cnt_res = await db.execute(
        select(func.count()).select_from(ServerMetric).where(ServerMetric.server_id == server_id)
    )
    available_samples = int(cnt_res.scalar_one() or 0)
    if available_samples < settings.ML_MIN_TRAIN_SAMPLES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                f"Insufficient baseline telemetry ({available_samples}/"
                f"{settings.ML_MIN_TRAIN_SAMPLES} samples) to train Isolation Forest"
            ),
        )

    # Per-server Redis concurrency lock prevents duplicate training stampedes
    job_id = f"train_{secrets.token_hex(8)}"
    lock_key = get_train_lock_key(server_id)
    acquired = await redis.set(
        lock_key,
        job_id,
        nx=True,
        ex=settings.ML_TRAIN_LOCK_TTL_SECONDS,
    )
    if not acquired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Model training job is already queued or running for this server",
        )

    job_payload = json.dumps(
        {
            "job_id": job_id,
            "server_id": str(server_id),
            "actor_user_id": str(current_user.id),
            "actor_role": current_user.role,
        }
    )
    await redis.lpush(settings.REDIS_ML_TRAIN_QUEUE, job_payload)

    await record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="ml_model.train_queued",
        target_type="server",
        target_id=str(server_id),
        details={"job_id": job_id, "available_samples": available_samples},
    )
    await db.commit()

    return TrainModelAcceptedResponse(job_id=job_id, server_id=server_id)
