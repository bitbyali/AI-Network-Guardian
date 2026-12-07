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
from app.schemas.metric import (
    FleetMetricSeriesResponse,
    MetricBucketPoint,
    MetricSeriesResponse,
)

router = APIRouter(prefix="/servers", tags=["metrics"])

BucketLiteral = Literal["10s", "1m", "5m", "1h", "6h", "1d"]

# Up to 30 full days in minutes (30 * 24 * 60 = 43,200)
MAX_LOOKBACK_MINUTES = 43_200

BUCKET_ALLOWLIST: dict[str, timedelta] = {
    "10s": timedelta(seconds=10),
    "1m": timedelta(minutes=1),
    "5m": timedelta(minutes=5),
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "1d": timedelta(days=1),
}


@router.get("/fleet/metrics", response_model=FleetMetricSeriesResponse)
async def get_fleet_metrics(
    bucket: BucketLiteral = Query(default="5m"),
    lookback_minutes: int = Query(default=60, ge=1, le=MAX_LOOKBACK_MINUTES),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> FleetMetricSeriesResponse:
    """Aggregate historical CPU, RAM, Disk, and RX/TX throughput across the entire fleet (up to 30 days)."""
    bucket_td = BUCKET_ALLOWLIST[bucket]
    since_ts = datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)

    # First average per server inside each bucket, then average CPU/RAM/Disk and sum RX/TX across nodes
    query = text(
        """
        WITH per_node AS (
            SELECT
                time_bucket(:bucket_td, ts) AS bucket,
                server_id,
                AVG(cpu_pct)::double precision AS cpu_avg,
                AVG(ram_pct)::double precision AS ram_avg,
                AVG(disk_pct)::double precision AS disk_avg,
                AVG(net_rx_bps)::double precision AS rx_avg,
                AVG(net_tx_bps)::double precision AS tx_avg
            FROM server_metrics
            WHERE ts >= :since_ts
            GROUP BY bucket, server_id
        )
        SELECT
            bucket,
            AVG(cpu_avg)::double precision AS cpu_pct_avg,
            AVG(ram_avg)::double precision AS ram_pct_avg,
            AVG(disk_avg)::double precision AS disk_pct_avg,
            SUM(rx_avg)::double precision AS net_rx_bps_avg,
            SUM(tx_avg)::double precision AS net_tx_bps_avg
        FROM per_node
        GROUP BY bucket
        ORDER BY bucket ASC
        """
    )

    rows = (
        await db.execute(
            query,
            {"bucket_td": bucket_td, "since_ts": since_ts},
        )
    ).mappings().all()

    points = [MetricBucketPoint(**dict(row)) for row in rows]
    return FleetMetricSeriesResponse(
        bucket_interval=bucket,
        lookback_minutes=lookback_minutes,
        points=points,
    )


@router.get("/{server_id}/metrics", response_model=MetricSeriesResponse)
async def get_server_metrics(
    server_id: uuid.UUID,
    bucket: BucketLiteral = Query(default="1m"),
    lookback_minutes: int = Query(default=60, ge=1, le=MAX_LOOKBACK_MINUTES),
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
            AVG(net_tx_bps)::double precision AS net_tx_bps_avg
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
        lookback_minutes=lookback_minutes,
        points=points,
    )
