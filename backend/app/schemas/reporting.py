import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ServerOutageWindowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    server_alias: str | None = None
    server_slug: str | None = None
    server_name: str | None = None
    started_at: datetime
    resolved_at: datetime | None = None
    duration_sec: int | None = None
    effective_duration_sec: int = 0
    severity: Literal["degraded", "offline"]
    reason: str | None = None


class ServerResourceMaxResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    server_alias: str | None = None
    server_slug: str | None = None
    server_name: str | None = None
    resource: Literal["cpu_pct", "ram_pct", "disk_pct", "net_throughput_bps"]
    max_value: float
    threshold_value: float | None = None
    threshold_crossed_at: datetime | None = None
    recorded_at: datetime


class TelegramOutageReport(BaseModel):
    """ساختار خروجی گزارش قطعی‌ها برای ingest کردن در ربات تلگرام."""

    generated_at: datetime
    total_outages: int
    resolved_outages: int
    ongoing_outages: int
    total_downtime_sec: int
    outages: list[ServerOutageWindowResponse]


class TelegramResourceMaxReport(BaseModel):
    """ساختار خروجی گزارش حداکثر منابع برای ingest کردن در ربات تلگرام."""

    generated_at: datetime
    servers: list[ServerResourceMaxResponse]


class FleetHealthReport(BaseModel):
    """گزارش جامع ناوگان سرور برای ربات تلگرام."""

    generated_at: datetime
    total_servers: int
    online_servers: int
    provisioning_servers: int = 0
    degraded_servers: int
    offline_servers: int
    total_outages: int
    ongoing_outages: int
    total_downtime_sec: int
    outages: list[ServerOutageWindowResponse]
    resource_maxima: list[ServerResourceMaxResponse]


class ReportThresholds(BaseModel):
    cpu_pct: float
    ram_pct: float
    disk_pct: float
    net_spike_multiplier: float


class ServerAnalyticalSummary(BaseModel):
    server_id: uuid.UUID
    slug: str
    display_name: str
    opaque_alias: str
    region: str
    vpn_type: str
    status: Literal["provisioning", "online", "degraded", "offline"]
    last_seen_at: datetime | None = None
    uptime_sec: int | None = None
    sample_count: int = 0
    sla_uptime_pct: float | None = None
    cpu_avg: float = 0.0
    cpu_max: float = 0.0
    ram_avg: float = 0.0
    ram_max: float = 0.0
    ram_used_mb_max: float = 0.0
    disk_avg: float = 0.0
    disk_max: float = 0.0
    load_1m_max: float = 0.0
    rx_bytes: float = 0.0
    tx_bytes: float = 0.0
    total_bytes: float = 0.0
    avg_bandwidth_bps: float = 0.0
    peak_bandwidth_bps: float = 0.0
    outage_count: int = 0
    ongoing_outage: bool = False
    downtime_sec: int = 0
    warnings: list[str] = []


class AnalyticalReportResponse(BaseModel):
    """گزارش تحلیلی، مقایسه‌ای و قابل‌فهم ناوگان در بازه زمانی انتخاب‌شده (تا ۳۰ روز)."""

    generated_at: datetime
    lookback_minutes: int
    window_start: datetime
    window_end: datetime
    health_grade: Literal["healthy", "warning", "critical", "idle"]
    total_servers: int
    online_servers: int
    provisioning_servers: int
    degraded_servers: int
    offline_servers: int
    monitored_servers: int
    total_samples: int
    fleet_sla_pct: float
    fleet_cpu_avg: float
    fleet_cpu_max: float
    fleet_ram_avg: float
    fleet_ram_max: float
    fleet_disk_avg: float
    fleet_disk_max: float
    total_rx_bytes: float
    total_tx_bytes: float
    total_traffic_bytes: float
    fleet_avg_bandwidth_bps: float
    fleet_peak_bandwidth_bps: float
    total_outages: int
    ongoing_outages: int
    resolved_outages: int
    total_downtime_sec: int
    thresholds: ReportThresholds
    servers: list[ServerAnalyticalSummary]
    outages: list[ServerOutageWindowResponse]
    resource_maxima: list[ServerResourceMaxResponse]
