import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    latest_anomaly_id: uuid.UUID | None
    dedup_fingerprint: str
    severity: Literal["info", "warning", "critical"]
    status: Literal["open", "acknowledged", "resolved"]
    reason_codes: list[str]
    incident_payload: dict[str, Any]
    occurrence_count: int
    first_triggered_at: datetime
    last_triggered_at: datetime
    cooldown_until: datetime
    acknowledged_by: uuid.UUID | None
    resolved_at: datetime | None
