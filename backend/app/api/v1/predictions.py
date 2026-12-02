import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.server import Server
from app.models.user import User
from app.schemas.prediction import ServerPredictionResponse
from app.services.prediction_service import generate_server_predictions

router = APIRouter(prefix="/servers", tags=["predictions"])


@router.get("/{server_id}/predictions", response_model=ServerPredictionResponse)
async def get_server_predictions(
    server_id: uuid.UUID,
    horizon_minutes: int = Query(default=60, ge=15, le=720),
    lookback_minutes: int = Query(default=180, ge=30, le=1440),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> ServerPredictionResponse:
    srv_res = await db.execute(select(Server.id).where(Server.id == server_id))
    if srv_res.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    return await generate_server_predictions(
        db,
        server_id=server_id,
        horizon_minutes=horizon_minutes,
        lookback_minutes=lookback_minutes,
    )
