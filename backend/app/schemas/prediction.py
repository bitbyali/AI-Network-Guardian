import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

TrendDirection = Literal["rising", "stable", "falling"]


class ResourceForecastSummary(BaseModel):
    metric: str
    current_value: float
    projected_value: float
    slope_per_hour: float
    trend: TrendDirection
    threshold: float | None = None
    hours_to_threshold: float | None = None


class ForecastPoint(BaseModel):
    ts: datetime
    is_forecast: bool
    cpu_pct: float
    ram_pct: float
    disk_pct: float
    total_throughput_bps: float
    packet_loss_pct: float


class ServerPredictionResponse(BaseModel):
    server_id: uuid.UUID
    status: Literal["ok", "insufficient_data"]
    horizon_minutes: int
    observed_buckets: int
    min_required_buckets: int
    summaries: list[ResourceForecastSummary]
    points: list[ForecastPoint]
