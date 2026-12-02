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


class PortSocketBucket(BaseModel):
    """Aggregate socket state counts per local service port (Zero-Log: NO client IPs)."""

    model_config = ConfigDict(extra="forbid")

    established: int = Field(default=0, ge=0, le=10_000_000)
    syn_recv: int = Field(default=0, ge=0, le=10_000_000)
    time_wait: int = Field(default=0, ge=0, le=10_000_000)
    close_wait: int = Field(default=0, ge=0, le=10_000_000)


class MetricIngestPayload(BaseModel):
    """
    Strict Zero-Log telemetry payload schema.
    extra='forbid' guarantees any unexpected or privacy-violating field (e.g., client IPs,
    DNS queries, packet payloads) is rejected immediately with HTTP 422.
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
    net_err_rate: float = Field(default=0.0, ge=0.0, le=1e9)
    net_drop_rate: float = Field(default=0.0, ge=0.0, le=1e9)

    sock_established: int = Field(default=0, ge=0, le=10_000_000)
    sock_syn_recv: int = Field(default=0, ge=0, le=10_000_000)
    sock_time_wait: int = Field(default=0, ge=0, le=10_000_000)
    sock_close_wait: int = Field(default=0, ge=0, le=10_000_000)
    port_socket_counts: dict[str, PortSocketBucket] = Field(default_factory=dict)

    tcp_latency_ms: float | None = Field(default=None, ge=0.0, le=60_000.0)
    tcp_jitter_ms: float | None = Field(default=None, ge=0.0, le=60_000.0)
    packet_loss_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    dns_resolve_ms: float | None = Field(default=None, ge=0.0, le=60_000.0)

    service_states: dict[str, ServiceStateLiteral] = Field(default_factory=dict)

    @field_validator("port_socket_counts")
    @classmethod
    def validate_port_socket_counts(
        cls, value: dict[str, PortSocketBucket]
    ) -> dict[str, PortSocketBucket]:
        if len(value) > MAX_JSONB_MAP_ENTRIES:
            raise ValueError(
                f"port_socket_counts cannot exceed {MAX_JSONB_MAP_ENTRIES} entries"
            )
        for port_str in value:
            if not PORT_DIGITS_RE.match(port_str):
                raise ValueError(f"Invalid port key '{port_str}': must be numeric 1..65535")
            port_num = int(port_str)
            if not (1 <= port_num <= 65535):
                raise ValueError(f"Port '{port_str}' out of valid TCP/UDP range 1..65535")
        return value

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
    sock_established_max: int
    sock_syn_recv_max: int
    tcp_latency_ms_avg: float | None
    packet_loss_pct_avg: float | None
    dns_resolve_ms_avg: float | None


class MetricSeriesResponse(BaseModel):
    server_id: uuid.UUID
    bucket_interval: str
    points: list[MetricBucketPoint]
