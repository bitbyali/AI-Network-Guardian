import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.server import Server
from app.models.user import User
from app.schemas.metric import MetricBucketPoint, MetricSeriesResponse

router = APIRouter(prefix="/servers", tags=["metrics"])

BUCKET_ALLOWLIST: dict[str, timedelta] = {
    "10s": timedelta(seconds=10),
    "1m": timedelta(minutes=1),
    "5m": timedelta(minutes=5),
    "1h": timedelta(hours=1),
}


@router.get("/{server_id}/metrics", response_model=MetricSeriesResponse)
async def get_server_metrics(
    server_id: uuid.UUID,
    bucket: Literal["10s", "1m", "5m", "1h"] = Query(default="1m"),
    lookback_minutes: int = Query(default=60, ge=1, le=10080),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> MetricSeriesResponse:
    srv_res = await db.execute(select(Server.id).where(Server.id == server_id))
    if srv_res.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found")

    bucket_td = BUCKET_ALLOWLIST[bucket]
    since_ts = datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)

    query = text(
        """
        SELECT
            time_bucket(:bucket_td, ts) AS bucket,
            AVG(cpu_pct)::double precision AS cpu_pct_avg,
            AVG(ram_pct)::double precision AS ram_pct_avg,
            AVG(disk_pct)::double precision AS disk_pct_avg,
            AVG(net_rx_bps)::double precision AS net_rx_bps_avg,
            AVG(net_tx_bps)::double precision AS net_tx_bps_avg,
            MAX(sock_established)::integer AS sock_established_max,
            MAX(sock_syn_recv)::integer AS sock_syn_recv_max,
            AVG(tcp_latency_ms)::double precision AS tcp_latency_ms_avg,
            AVG(packet_loss_pct)::double precision AS packet_loss_pct_avg,
            AVG(dns_resolve_ms)::double precision AS dns_resolve_ms_avg
        FROM server_metrics
        WHERE server_id = :server_id
          AND ts >= :since_ts
        GROUP BY bucket
        ORDER BY bucket ASC
        """
    )

    rows = (
        await db.execute(
            query,
            {"bucket_td": bucket_td, "server_id": server_id, "since_ts": since_ts},
        )
    ).mappings().all()

    points = [MetricBucketPoint(**dict(row)) for row in rows]
    return MetricSeriesResponse(
        server_id=server_id,
        bucket_interval=bucket,
        points=points,
    )
