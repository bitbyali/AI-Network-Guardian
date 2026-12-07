import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ServerOutageWindowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    server_alias: str | None = None
    started_at: datetime
    resolved_at: datetime | None = None
    duration_sec: int | None = None
    severity: Literal["degraded", "offline"]
    reason: str | None = None


class ServerResourceMaxResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    server_alias: str | None = None
    resource: Literal["cpu_pct", "ram_pct", "disk_pct", "net_throughput_bps"]
    max_value: float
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
    """گزارش جامع đội سرور برای ربات تلگرام (ساختار championnats)."""

    generated_at: datetime
    total_servers: int
    online_servers: int
    degraded_servers: int
    offline_servers: int
    total_outages: int
    ongoing_outages: int
    total_downtime_sec: int
    outages: list[ServerOutageWindowResponse]
    resource_maxima: list[ServerResourceMaxResponse]
