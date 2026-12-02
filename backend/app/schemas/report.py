import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AuditEntrySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    occurred_at: datetime
    actor_user_id: uuid.UUID | None
    actor_role: str | None
    action: str
    target_type: str
    target_id: str | None
    details: dict[str, Any]


class FleetReportSummaryResponse(BaseModel):
    generated_at: datetime
    total_servers: int
    online_servers: int
    open_alerts: int
    critical_open_alerts: int
    anomalies_last_24h: int
    reason_code_counts: dict[str, int]
    recent_audit_logs: list[AuditEntrySummary]
