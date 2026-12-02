import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class FeatureAttributionItem(BaseModel):
    observed: float
    baseline_median: float
    z_score: float
    weight: float


class AnomalyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    detected_at: datetime
    detector_type: Literal["zscore_coldstart", "isolation_forest"]
    model_version: str | None
    anomaly_score: float
    severity: Literal["info", "warning", "critical"]
    reason_codes: list[str]
    feature_attributions: dict[str, FeatureAttributionItem]
    metric_snapshot: dict[str, float]


class MLModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    server_id: uuid.UUID
    version: str
    artifact_relpath: str
    sha256_checksum: str
    sample_count: int
    training_metrics: dict[str, Any]
    is_active: bool
    trained_at: datetime


class ServerModelStatusResponse(BaseModel):
    server_id: uuid.UUID
    detector_mode: Literal["zscore_coldstart", "isolation_forest"]
    available_samples: int
    min_train_samples: int
    ready_for_training: bool
    active_model: MLModelResponse | None
    models: list[MLModelResponse]


class TrainModelAcceptedResponse(BaseModel):
    status: Literal["queued"] = "queued"
    job_id: str
    server_id: uuid.UUID
