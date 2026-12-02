import json
from datetime import datetime, timedelta, timezone

from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.anomaly_alert import Alert, Anomaly
from app.models.server import Server
from ml.explainability.attribution import build_language_neutral_incident_payload
from ml.pipelines.features import ScoringDecision

_SEVERITY_RANK: dict[str, int] = {
    "info": 1,
    "warning": 2,
    "critical": 3,
}


async def evaluate_and_upsert_alert(
    db: AsyncSession,
    redis: Redis,
    *,
    server: Server,
    anomaly: Anomaly,
    decision: ScoringDecision,
) -> tuple[Alert, bool]:
    """
    Race-safe Alert Deduplication & Cooldown Engine:
    1. Acquires a PostgreSQL `SELECT ... FOR UPDATE` lock on the parent `Server` row so
       concurrent anomalies for the same server serialize cleanly (preventing duplicate phantom inserts).
    2. Deduplicates active (`open`/`acknowledged`) or within-cooldown incidents matching
       `dedup_fingerprint = "{server.id}:{primary_reason_code}"`.
    3. Stores strictly language-neutral `reason_codes` + `incident_payload`.
    4. Emits SSE events only for brand-new incidents or severity escalations (`warning` -> `critical`).
    Returns `(alert, sse_broadcast_sent)`.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    cooldown_delta = timedelta(seconds=settings.ALERT_COOLDOWN_SECONDS)

    # Row-level lock on parent server serializes alert creation/deduplication per node
    await db.execute(select(Server.id).where(Server.id == server.id).with_for_update())

    primary_reason = (
        decision.reason_codes[0] if decision.reason_codes else "MULTI_METRIC_OUTLIER"
    )
    fingerprint = f"{server.id}:{primary_reason}"

    incident_payload = build_language_neutral_incident_payload(
        detector_type=decision.detector_type,
        model_version=decision.model_version,
        anomaly_score=decision.anomaly_score,
        reason_codes=decision.reason_codes,
        feature_attributions=decision.feature_attributions,
    )

    existing_stmt = (
        select(Alert)
        .where(
            Alert.server_id == server.id,
            Alert.dedup_fingerprint == fingerprint,
        )
        .order_by(Alert.last_triggered_at.desc())
        .limit(1)
        .with_for_update()
    )
    existing = (await db.execute(existing_stmt)).scalar_one_or_none()

    is_dedup_window_active = existing is not None and (
        existing.status in ("open", "acknowledged") or existing.cooldown_until > now
    )

    if is_dedup_window_active and existing is not None:
        existing.occurrence_count += 1
        existing.latest_anomaly_id = anomaly.id
        existing.last_triggered_at = now
        existing.cooldown_until = now + cooldown_delta
        existing.incident_payload = incident_payload

        merged_codes = list(existing.reason_codes)
        for code in decision.reason_codes:
            if code not in merged_codes:
                merged_codes.append(code)
        existing.reason_codes = merged_codes

        escalated = (
            _SEVERITY_RANK.get(decision.severity, 1)
            > _SEVERITY_RANK.get(existing.severity, 1)
        )
        if escalated:
            existing.severity = decision.severity
            if existing.status == "resolved":
                existing.status = "open"
                existing.resolved_at = None

        await db.flush()

        if escalated:
            await _publish_alert_sse(redis, "alert.escalated", server, existing)
            return existing, True
        return existing, False

    new_alert = Alert(
        server_id=server.id,
        latest_anomaly_id=anomaly.id,
        dedup_fingerprint=fingerprint,
        severity=decision.severity,
        status="open",
        reason_codes=decision.reason_codes,
        incident_payload=incident_payload,
        occurrence_count=1,
        first_triggered_at=now,
        last_triggered_at=now,
        cooldown_until=now + cooldown_delta,
    )
    db.add(new_alert)
    await db.flush()

    await _publish_alert_sse(redis, "alert.triggered", server, new_alert)
    return new_alert, True


async def _publish_alert_sse(
    redis: Redis,
    event_type: str,
    server: Server,
    alert: Alert,
) -> None:
    settings = get_settings()
    message = json.dumps(
        {
            "event": event_type,
            "alert_id": str(alert.id),
            "server_id": str(server.id),
            "slug": server.slug,
            "opaque_alias": server.opaque_alias,
            "severity": alert.severity,
            "status": alert.status,
            "reason_codes": alert.reason_codes,
            "occurrence_count": alert.occurrence_count,
            "last_triggered_at": alert.last_triggered_at.isoformat(),
        }
    )
    await redis.publish(settings.REDIS_SSE_CHANNEL, message)
