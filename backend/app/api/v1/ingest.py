import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError
from redis.asyncio import Redis
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.hmac_auth import verify_agent_hmac_request
from app.db.session import get_db, get_redis
from app.models.metric import ServerMetric
from app.models.server import Server
from app.api.v1.reporting import _update_outage_window, _update_resource_maxima
from app.schemas.metric import IngestAcceptedResponse, MetricIngestPayload

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post(
    "/metrics",
    response_model=IngestAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def ingest_metrics(
    verified: tuple[Server, bytes] = Depends(verify_agent_hmac_request),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> IngestAcceptedResponse:
    """
    Non-blocking HMAC-authenticated telemetry ingestion endpoint.
    Validates strict Zero-Log schema, writes to TimescaleDB hypertable, publishes SSE event,
    tracks server outage windows & resource maxima, and returns 202 Accepted.
    """
    settings = get_settings()
    server, raw_body = verified

    try:
        payload = MetricIngestPayload.model_validate_json(raw_body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=json.loads(exc.json()),
        ) from exc

    # Enforce per-server allowlisted systemd unit list if configured
    if server.allowed_services:
        allowed_set = set(server.allowed_services)
        disallowed = [svc for svc in payload.service_states if svc not in allowed_set]
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Service(s) not in server allowlist: {disallowed}",
            )

    # Capture previous status before mutation so outage windows can be tracked
    previous_status = server.status

    ts_utc = (
        payload.ts.astimezone(timezone.utc)
        if payload.ts.tzinfo is not None
        else payload.ts.replace(tzinfo=timezone.utc)
    )

    stmt = (
        pg_insert(ServerMetric)
        .values(
            ts=ts_utc,
            server_id=server.id,
            cpu_pct=payload.cpu_pct,
            load_1m=payload.load_1m,
            ram_pct=payload.ram_pct,
            ram_used_mb=payload.ram_used_mb,
            disk_pct=payload.disk_pct,
            uptime_sec=payload.uptime_sec,
            net_rx_bps=payload.net_rx_bps,
            net_tx_bps=payload.net_tx_bps,
            net_rx_pps=payload.net_rx_pps,
            net_tx_pps=payload.net_tx_pps,
            service_states=payload.service_states,
        )
        .on_conflict_do_nothing(index_elements=["ts", "server_id"])
    )
    await db.execute(stmt)

    server.last_seen_at = datetime.now(timezone.utc)
    server.status = "online"

    # Track outage window transitions & resource maxima atomically
    await _update_outage_window(db, server, previous_status, "online")
    await _update_resource_maxima(
        db,
        server,
        payload.cpu_pct,
        payload.ram_pct,
        payload.disk_pct,
        payload.net_rx_bps,
        payload.net_tx_bps,
    )
    await db.commit()

    live_event = json.dumps(
        {
            "event": "metric.ingested",
            "server_id": str(server.id),
            "slug": server.slug,
            "ts": ts_utc.isoformat(),
            "cpu_pct": payload.cpu_pct,
            "ram_pct": payload.ram_pct,
            "disk_pct": payload.disk_pct,
            "net_rx_bps": payload.net_rx_bps,
            "net_tx_bps": payload.net_tx_bps,
        }
    )
    await redis.publish(settings.REDIS_SSE_CHANNEL, live_event)

    return IngestAcceptedResponse(server_id=server.id, ts=ts_utc)
