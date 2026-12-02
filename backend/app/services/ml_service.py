import asyncio
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from redis.asyncio import Redis
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.models.anomaly_alert import Alert, Anomaly, MLModel
from app.models.metric import ServerMetric
from app.models.server import Server
from app.services.alert_engine import evaluate_and_upsert_alert
from ml.pipelines.cold_start import score_cold_start
from ml.pipelines.features import FEATURE_NAMES, ScoringDecision
from ml.pipelines.isolation_forest import (
    score_with_isolation_forest,
    train_isolation_forest_bundle,
)
from ml.pipelines.registry import (
    ModelIntegrityError,
    load_verified_artifact,
    save_verified_artifact,
)

# Verified in-memory model bundle cache keyed by (server_id, version, expected_sha256)
_VERIFIED_BUNDLE_CACHE: dict[tuple[uuid.UUID, str, str], dict[str, Any]] = {}


def _metric_row_to_dict(metric: ServerMetric) -> dict[str, Any]:
    return {feat: getattr(metric, feat) for feat in FEATURE_NAMES}


def _load_or_verify_cached_bundle(
    *,
    artifacts_dir: str,
    server_id: uuid.UUID,
    version: str,
    artifact_relpath: str,
    expected_sha256: str,
) -> dict[str, Any]:
    """
    Verify on-disk SHA-256 checksum on EVERY access (~0.1ms for ~150KB skops artifact)
    before returning a cached bundle, or load & type-audit via `load_verified_artifact`.
    Guarantees both pre-load and mid-runtime disk tampering fail closed immediately.
    """
    cache_key = (server_id, version, expected_sha256.lower())
    if cache_key in _VERIFIED_BUNDLE_CACHE:
        root = Path(artifacts_dir).resolve()
        target = (root / artifact_relpath).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            _VERIFIED_BUNDLE_CACHE.pop(cache_key, None)
            raise ModelIntegrityError(f"Cached model artifact missing or invalid: {artifact_relpath}")
        actual_sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
        if not hmac.compare_digest(actual_sha256, expected_sha256.lower()):
            _VERIFIED_BUNDLE_CACHE.pop(cache_key, None)
            raise ModelIntegrityError(
                "SHA-256 checksum mismatch detected on active model artifact"
            )
        return _VERIFIED_BUNDLE_CACHE[cache_key]

    bundle = load_verified_artifact(
        artifacts_dir=artifacts_dir,
        artifact_relpath=artifact_relpath,
        expected_sha256=expected_sha256,
    )
    _VERIFIED_BUNDLE_CACHE[cache_key] = bundle
    return bundle


async def train_server_isolation_forest(
    db: AsyncSession,
    *,
    server_id: uuid.UUID,
    actor_user_id: uuid.UUID | None = None,
    actor_role: str | None = None,
) -> MLModel:
    """
    Train, serialize (`skops.io`), checksum, and activate a per-server Isolation Forest model.
    """
    settings = get_settings()
    srv_res = await db.execute(select(Server).where(Server.id == server_id))
    server = srv_res.scalar_one_or_none()
    if server is None:
        raise ValueError(f"Server {server_id} not found")

    max_train_window = max(500, settings.ML_MIN_TRAIN_SAMPLES * 4)
    metrics_res = await db.execute(
        select(ServerMetric)
        .where(ServerMetric.server_id == server_id)
        .order_by(ServerMetric.ts.desc())
        .limit(max_train_window)
    )
    # Chronological order
    rows_orm = list(reversed(metrics_res.scalars().all()))
    if len(rows_orm) < settings.ML_MIN_TRAIN_SAMPLES:
        raise ValueError(
            f"Insufficient baseline metrics ({len(rows_orm)}/{settings.ML_MIN_TRAIN_SAMPLES}) "
            f"to train Isolation Forest for server {server_id}"
        )

    training_dicts = [_metric_row_to_dict(m) for m in rows_orm]
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    version = f"iforest-{str(server_id)[:8]}-{ts_tag}-{secrets.token_hex(3)}"

    def _fit_and_persist() -> tuple[str, str, dict[str, Any]]:
        bundle, train_metrics = train_isolation_forest_bundle(
            training_dicts,
            version=version,
        )
        relpath, sha256_hex = save_verified_artifact(
            bundle,
            artifacts_dir=settings.ML_ARTIFACTS_DIR,
            server_id=server_id,
            version=version,
        )
        return relpath, sha256_hex, train_metrics

    relpath, sha256_hex, train_metrics = await asyncio.to_thread(_fit_and_persist)

    # Deactivate prior active models for this server
    await db.execute(
        update(MLModel)
        .where(MLModel.server_id == server_id, MLModel.is_active.is_(True))
        .values(is_active=False)
    )

    model_row = MLModel(
        server_id=server_id,
        version=version,
        artifact_relpath=relpath,
        sha256_checksum=sha256_hex,
        sample_count=len(training_dicts),
        training_metrics=train_metrics,
        is_active=True,
        trained_at=datetime.now(timezone.utc),
    )
    db.add(model_row)
    await db.flush()

    await record_audit_log(
        db,
        actor_user_id=actor_user_id,
        actor_role=actor_role or "system",
        action="ml_model.trained",
        target_type="ml_model",
        target_id=str(model_row.id),
        details={
            "server_id": str(server_id),
            "version": version,
            "sample_count": len(training_dicts),
            "sha256_checksum": sha256_hex,
        },
    )
    await db.commit()
    await db.refresh(model_row)
    return model_row


async def score_server_metric_sample(
    db: AsyncSession,
    redis: Redis,
    *,
    server_id: uuid.UUID,
    ts: datetime,
) -> tuple[Anomaly | None, Alert | None]:
    """
    Score a single ingested `(server_id, ts)` sample using either the server's verified active
    Isolation Forest model or the Cold-Start rolling Median/MAD detector.
    """
    settings = get_settings()

    srv_res = await db.execute(select(Server).where(Server.id == server_id))
    server = srv_res.scalar_one_or_none()
    if server is None:
        return None, None

    target_res = await db.execute(
        select(ServerMetric).where(
            ServerMetric.server_id == server_id,
            ServerMetric.ts == ts,
        )
    )
    target_metric = target_res.scalar_one_or_none()
    if target_metric is None:
        return None, None

    candidate_dict = _metric_row_to_dict(target_metric)

    active_model_res = await db.execute(
        select(MLModel)
        .where(MLModel.server_id == server_id, MLModel.is_active.is_(True))
        .order_by(MLModel.trained_at.desc())
        .limit(1)
    )
    active_model = active_model_res.scalar_one_or_none()

    decision: ScoringDecision | None
    if active_model is not None:
        try:
            bundle = await asyncio.to_thread(
                _load_or_verify_cached_bundle,
                artifacts_dir=settings.ML_ARTIFACTS_DIR,
                server_id=server_id,
                version=active_model.version,
                artifact_relpath=active_model.artifact_relpath,
                expected_sha256=active_model.sha256_checksum,
            )
        except ModelIntegrityError as exc:
            await record_audit_log(
                db,
                action="ml_model.integrity_violation",
                target_type="ml_model",
                target_id=str(active_model.id),
                details={
                    "server_id": str(server_id),
                    "version": active_model.version,
                    "reason": str(exc),
                },
            )
            await db.commit()
            raise

        decision = await asyncio.to_thread(
            score_with_isolation_forest,
            bundle,
            candidate_dict,
        )
    else:
        history_res = await db.execute(
            select(ServerMetric)
            .where(
                ServerMetric.server_id == server_id,
                ServerMetric.ts < ts,
            )
            .order_by(ServerMetric.ts.desc())
            .limit(settings.ML_ROLLING_WINDOW_SIZE)
        )
        baseline_rows = [_metric_row_to_dict(m) for m in reversed(history_res.scalars().all())]
        decision = await asyncio.to_thread(
            score_cold_start,
            baseline_rows,
            candidate_dict,
            min_samples=settings.ML_COLDSTART_MIN_SAMPLES,
        )

    if decision is None or not decision.is_anomaly:
        return None, None

    anomaly = Anomaly(
        server_id=server_id,
        detected_at=ts,
        detector_type=decision.detector_type,
        model_version=decision.model_version,
        anomaly_score=decision.anomaly_score,
        severity=decision.severity,
        reason_codes=decision.reason_codes,
        feature_attributions=decision.feature_attributions,
        metric_snapshot=decision.metric_snapshot,
    )
    db.add(anomaly)
    await db.flush()

    alert, _ = await evaluate_and_upsert_alert(
        db,
        redis,
        server=server,
        anomaly=anomaly,
        decision=decision,
    )
    await db.commit()
    await db.refresh(anomaly)
    await db.refresh(alert)
    return anomaly, alert
