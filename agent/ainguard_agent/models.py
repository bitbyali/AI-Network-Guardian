import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ainguard_agent.config import MAX_ALLOWLIST_ITEMS, SYSTEMD_UNIT_RE

PORT_DIGITS_RE = re.compile(r"^[1-9][0-9]{0,4}$")

ServiceStateLiteral = Literal[
    "active",
    "inactive",
    "failed",
    "activating",
    "deactivating",
    "unknown",
]


class MetricSample(BaseModel):
    """
    Outbound telemetry sample matching backend MetricIngestPayload 1-for-1.
    Preserves original observation timestamp `ts` across buffered retries.

    Zero-Log invariant: NO socket state, client IPs, DNS queries, or packet payloads
    are ever included.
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

    tcp_latency_ms: float | None = Field(default=None, ge=0.0, le=60_000.0)
    tcp_jitter_ms: float | None = Field(default=None, ge=0.0, le=60_000.0)
    packet_loss_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    dns_resolve_ms: float | None = Field(default=None, ge=0.0, le=60_000.0)

    service_states: dict[str, ServiceStateLiteral] = Field(default_factory=dict)

    @field_validator("service_states")
    @classmethod
    def check_services(
        cls, value: dict[str, ServiceStateLiteral]
    ) -> dict[str, ServiceStateLiteral]:
        if len(value) > MAX_ALLOWLIST_ITEMS:
            raise ValueError(f"service_states cannot exceed {MAX_ALLOWLIST_ITEMS} entries")
        for unit in value:
            if not SYSTEMD_UNIT_RE.match(unit):
                raise ValueError(f"Invalid systemd unit '{unit}'")
        return value

    def to_json_bytes(self) -> bytes:
        return self.model_dump_json().encode("utf-8")
