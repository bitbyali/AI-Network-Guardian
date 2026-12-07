import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.server import SYSTEMD_UNIT_RE

PORT_DIGITS_RE = re.compile(r"^[1-9][0-9]{0,4}$")
MAX_JSONB_MAP_ENTRIES = 20


ServiceStateLiteral = Literal[
    "active",
    "inactive",
    "failed",
    "activating",
    "deactivating",
    "unknown",
]


class MetricIngestPayload(BaseModel):
    """
    Strict Zero-Log telemetry payload schema.
    extra='forbid' guarantees any unexpected or privacy-violating field (e.g., client IPs,
    DNS queries, packet payloads, socket states, TCP latency, packet loss) is rejected
    immediately with HTTP 422.
    """

    model_config = ConfigDict(extra="forbid")

    ts: datetime
    cpu_pct: float = Field(..., ge=0.0, le=100.0)
    load_1m: float = Field(..., ge=0.0, le=10_000.0)
    ram_pct: float = Field(..., ge=0.0, le=100.0)
    ram_used_mb: float = Field(..., ge=0.0, le=100_000_000.0)
    disk_pct: float = Field(..., ge=0.0, le=100.0)
    uptime_sec: int = Field(..., ge=0, le=10_000_000_000)

    net_rx_bps: float = Field(..., ge=0.0, le=1e14)
    net_tx_bps: float = Field(..., ge=0.0, le=1e14)
    net_rx_pps: float = Field(..., ge=0.0, le=1e11)
    net_tx_pps: float = Field(..., ge=0.0, le=1e11)

    service_states: dict[str, ServiceStateLiteral] = Field(default_factory=dict)

    @field_validator("service_states")
    @classmethod
    def validate_service_states(
        cls, value: dict[str, ServiceStateLiteral]
    ) -> dict[str, ServiceStateLiteral]:
        if len(value) > MAX_JSONB_MAP_ENTRIES:
            raise ValueError(f"service_states cannot exceed {MAX_JSONB_MAP_ENTRIES} entries")
        for unit_name in value:
            if not SYSTEMD_UNIT_RE.match(unit_name):
                raise ValueError(
                    f"Invalid systemd unit key '{unit_name}': fails strict allowlist regex"
                )
        return value


class IngestAcceptedResponse(BaseModel):
    status: Literal["accepted"] = "accepted"
    server_id: uuid.UUID
    ts: datetime


class MetricBucketPoint(BaseModel):
    bucket: datetime
    cpu_pct_avg: float
    ram_pct_avg: float
    disk_pct_avg: float
    net_rx_bps_avg: float
    net_tx_bps_avg: float


class MetricSeriesResponse(BaseModel):
    server_id: uuid.UUID
    bucket_interval: str
    lookback_minutes: int = 60
    points: list[MetricBucketPoint]


class FleetMetricSeriesResponse(BaseModel):
    bucket_interval: str
    lookback_minutes: int
    points: list[MetricBucketPoint]
