import math
import uuid
from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.prediction import (
    ForecastPoint,
    ResourceForecastSummary,
    ServerPredictionResponse,
    TrendDirection,
)

MIN_FORECAST_BUCKETS = 6
EWMA_ALPHA = 0.35


def _ewma(values: list[float], alpha: float = EWMA_ALPHA) -> list[float]:
    if not values:
        return []
    smoothed = [float(values[0])]
    for v in values[1:]:
        smoothed.append(alpha * float(v) + (1.0 - alpha) * smoothed[-1])
    return smoothed


def _linear_slope_per_minute(times_min: np.ndarray, y: np.ndarray) -> float:
    if times_min.size < 2:
        return 0.0
    t_centered = times_min - float(np.mean(times_min))
    denom = float(np.sum(t_centered * t_centered))
    if denom <= 1e-9:
        return 0.0
    y_centered = y - float(np.mean(y))
    slope = float(np.sum(t_centered * y_centered) / denom)
    return slope if math.isfinite(slope) else 0.0


def _classify_trend(slope_per_hour: float, deadband_per_hour: float) -> TrendDirection:
    if slope_per_hour > deadband_per_hour:
        return "rising"
    if slope_per_hour < -deadband_per_hour:
        return "falling"
    return "stable"


def _build_resource_summary(
    *,
    metric: str,
    smoothed_vals: list[float],
    slope_per_min: float,
    horizon_minutes: int,
    deadband_per_hour: float,
    clamp_min: float = 0.0,
    clamp_max: float | None = 100.0,
    threshold: float | None = 90.0,
) -> ResourceForecastSummary:
    current = float(smoothed_vals[-1])
    slope_hr = slope_per_min * 60.0
    if not math.isfinite(slope_hr):
        slope_hr = 0.0

    raw_proj = current + slope_per_min * horizon_minutes
    if clamp_max is not None:
        projected = max(clamp_min, min(clamp_max, raw_proj))
    else:
        projected = max(clamp_min, raw_proj)

    trend = _classify_trend(slope_hr, deadband_per_hour)

    # Return hours_to_threshold = None whenever slope <= 0 or trend is not rising (never negative/Inf)
    eta_hours: float | None = None
    if threshold is not None and slope_hr > deadband_per_hour:
        if current >= threshold:
            eta_hours = 0.0
        else:
            raw_eta = (threshold - current) / slope_hr
            if math.isfinite(raw_eta) and 0.0 <= raw_eta <= 8760.0:
                eta_hours = round(raw_eta, 2)

    return ResourceForecastSummary(
        metric=metric,
        current_value=round(current, 3),
        projected_value=round(projected, 3),
        slope_per_hour=round(slope_hr, 4),
        trend=trend,
        threshold=threshold,
        hours_to_threshold=eta_hours,
    )


async def generate_server_predictions(
    db: AsyncSession,
    *,
    server_id: uuid.UUID,
    horizon_minutes: int = 60,
    lookback_minutes: int = 180,
) -> ServerPredictionResponse:
    since_ts = datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)

    query = text(
        """
        SELECT
            time_bucket(INTERVAL '1 minute', ts) AS bucket,
            AVG(cpu_pct)::double precision AS cpu_pct,
            AVG(ram_pct)::double precision AS ram_pct,
            AVG(disk_pct)::double precision AS disk_pct,
            AVG(net_rx_bps + net_tx_bps)::double precision AS total_bps,
            COALESCE(AVG(packet_loss_pct), 0.0)::double precision AS packet_loss_pct
        FROM server_metrics
        WHERE server_id = :server_id
          AND ts >= :since_ts
        GROUP BY bucket
        ORDER BY bucket ASC
        """
    )

    rows = (
        await db.execute(query, {"server_id": server_id, "since_ts": since_ts})
    ).mappings().all()

    observed_count = len(rows)
    if observed_count < MIN_FORECAST_BUCKETS:
        return ServerPredictionResponse(
            server_id=server_id,
            status="insufficient_data",
            horizon_minutes=horizon_minutes,
            observed_buckets=observed_count,
            min_required_buckets=MIN_FORECAST_BUCKETS,
            summaries=[],
            points=[],
        )

    buckets: list[datetime] = [r["bucket"] for r in rows]
    t0 = buckets[0]
    times_min = np.asarray(
        [(b - t0).total_seconds() / 60.0 for b in buckets], dtype=np.float64
    )

    cpu_s = _ewma([float(r["cpu_pct"]) for r in rows])
    ram_s = _ewma([float(r["ram_pct"]) for r in rows])
    disk_s = _ewma([float(r["disk_pct"]) for r in rows])
    bps_s = _ewma([float(r["total_bps"]) for r in rows])
    loss_s = _ewma([float(r["packet_loss_pct"]) for r in rows])

    cpu_slope = _linear_slope_per_minute(times_min, np.asarray(cpu_s))
    ram_slope = _linear_slope_per_minute(times_min, np.asarray(ram_s))
    disk_slope = _linear_slope_per_minute(times_min, np.asarray(disk_s))
    bps_slope = _linear_slope_per_minute(times_min, np.asarray(bps_s))
    loss_slope = _linear_slope_per_minute(times_min, np.asarray(loss_s))

    summaries = [
        _build_resource_summary(
            metric="ram_pct",
            smoothed_vals=ram_s,
            slope_per_min=ram_slope,
            horizon_minutes=horizon_minutes,
            deadband_per_hour=0.25,
            threshold=90.0,
        ),
        _build_resource_summary(
            metric="disk_pct",
            smoothed_vals=disk_s,
            slope_per_min=disk_slope,
            horizon_minutes=horizon_minutes,
            deadband_per_hour=0.05,
            threshold=90.0,
        ),
        _build_resource_summary(
            metric="cpu_pct",
            smoothed_vals=cpu_s,
            slope_per_min=cpu_slope,
            horizon_minutes=horizon_minutes,
            deadband_per_hour=0.5,
            threshold=90.0,
        ),
        _build_resource_summary(
            metric="total_throughput_bps",
            smoothed_vals=bps_s,
            slope_per_min=bps_slope,
            horizon_minutes=horizon_minutes,
            deadband_per_hour=250_000.0,
            clamp_max=None,
            threshold=None,
        ),
        _build_resource_summary(
            metric="packet_loss_pct",
            smoothed_vals=loss_s,
            slope_per_min=loss_slope,
            horizon_minutes=horizon_minutes,
            deadband_per_hour=0.2,
            threshold=5.0,
        ),
    ]

    # Emit up to last 30 observed buckets + projected future steps
    start_idx = max(0, observed_count - 30)
    points: list[ForecastPoint] = []
    for idx in range(start_idx, observed_count):
        points.append(
            ForecastPoint(
                ts=buckets[idx],
                is_forecast=False,
                cpu_pct=round(max(0.0, min(100.0, cpu_s[idx])), 2),
                ram_pct=round(max(0.0, min(100.0, ram_s[idx])), 2),
                disk_pct=round(max(0.0, min(100.0, disk_s[idx])), 2),
                total_throughput_bps=round(max(0.0, bps_s[idx]), 2),
                packet_loss_pct=round(max(0.0, min(100.0, loss_s[idx])), 2),
            )
        )

    last_ts = buckets[-1]
    step_minutes = max(5, horizon_minutes // 12)
    for delta_m in range(step_minutes, horizon_minutes + 1, step_minutes):
        points.append(
            ForecastPoint(
                ts=last_ts + timedelta(minutes=delta_m),
                is_forecast=True,
                cpu_pct=round(max(0.0, min(100.0, cpu_s[-1] + cpu_slope * delta_m)), 2),
                ram_pct=round(max(0.0, min(100.0, ram_s[-1] + ram_slope * delta_m)), 2),
                disk_pct=round(max(0.0, min(100.0, disk_s[-1] + disk_slope * delta_m)), 2),
                total_throughput_bps=round(max(0.0, bps_s[-1] + bps_slope * delta_m), 2),
                packet_loss_pct=round(
                    max(0.0, min(100.0, loss_s[-1] + loss_slope * delta_m)), 2
                ),
            )
        )

    return ServerPredictionResponse(
        server_id=server_id,
        status="ok",
        horizon_minutes=horizon_minutes,
        observed_buckets=observed_count,
        min_required_buckets=MIN_FORECAST_BUCKETS,
        summaries=summaries,
        points=points,
    )
