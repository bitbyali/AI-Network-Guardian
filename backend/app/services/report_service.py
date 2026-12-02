import csv
import io
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.anomaly_alert import Alert, Anomaly
from app.models.audit_log import AuditLog
from app.models.server import Server
from app.schemas.report import AuditEntrySummary, FleetReportSummaryResponse

_FORMULA_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> str:
    """
    Neutralize OWASP CSV / Spreadsheet Formula Injection.
    Any string starting with '=', '+', '-', '@', TAB, or CR is prefixed with a single quote.
    """
    if value is None:
        return ""
    if isinstance(value, (list, dict)):
        raw = json.dumps(value, ensure_ascii=False)
    else:
        raw = str(value)

    if raw.startswith(_FORMULA_DANGEROUS_PREFIXES):
        return f"'{raw}"
    return raw


async def build_fleet_report_summary(
    db: AsyncSession,
    *,
    include_audit_logs: bool,
) -> FleetReportSummaryResponse:
    now = datetime.now(timezone.utc)
    since_24h = now - timedelta(hours=24)

    total_servers = int(
        (await db.execute(select(func.count()).select_from(Server))).scalar_one() or 0
    )
    online_servers = int(
        (
            await db.execute(
                select(func.count()).select_from(Server).where(Server.status == "online")
            )
        ).scalar_one()
        or 0
    )
    open_alerts = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Alert)
                .where(Alert.status.in_(("open", "acknowledged")))
            )
        ).scalar_one()
        or 0
    )
    critical_open_alerts = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Alert)
                .where(
                    Alert.status.in_(("open", "acknowledged")),
                    Alert.severity == "critical",
                )
            )
        ).scalar_one()
        or 0
    )

    recent_anom_rows = (
        await db.execute(
            select(Anomaly.reason_codes).where(Anomaly.detected_at >= since_24h)
        )
    ).scalars().all()

    reason_counts: dict[str, int] = {}
    for codes in recent_anom_rows:
        for code in codes or []:
            reason_counts[code] = reason_counts.get(code, 0) + 1

    audit_items: list[AuditEntrySummary] = []
    if include_audit_logs:
        audit_rows = (
            await db.execute(select(AuditLog).order_by(AuditLog.occurred_at.desc()).limit(25))
        ).scalars().all()
        audit_items = [AuditEntrySummary.model_validate(a) for a in audit_rows]

    return FleetReportSummaryResponse(
        generated_at=now,
        total_servers=total_servers,
        online_servers=online_servers,
        open_alerts=open_alerts,
        critical_open_alerts=critical_open_alerts,
        anomalies_last_24h=len(recent_anom_rows),
        reason_code_counts=reason_counts,
        recent_audit_logs=audit_items,
    )


async def generate_bounded_export(
    db: AsyncSession,
    *,
    scope: Literal["alerts", "anomalies", "servers"],
    export_format: Literal["json", "csv"],
    limit: int = 1000,
) -> tuple[str, str]:
    """
    Produce bounded (<= REPORT_EXPORT_MAX_ROWS) Zero-Log JSON or formula-safe CSV export.
    Returns `(content_body, media_type)`.
    """
    settings = get_settings()
    safe_limit = min(max(1, limit), settings.REPORT_EXPORT_MAX_ROWS)

    records: list[dict[str, Any]] = []
    columns: list[str]

    if scope == "alerts":
        columns = [
            "id",
            "server_id",
            "severity",
            "status",
            "reason_codes",
            "occurrence_count",
            "first_triggered_at",
            "last_triggered_at",
        ]
        rows = (
            await db.execute(
                select(Alert).order_by(Alert.last_triggered_at.desc()).limit(safe_limit)
            )
        ).scalars().all()
        for r in rows:
            records.append(
                {
                    "id": str(r.id),
                    "server_id": str(r.server_id),
                    "severity": r.severity,
                    "status": r.status,
                    "reason_codes": r.reason_codes,
                    "occurrence_count": r.occurrence_count,
                    "first_triggered_at": r.first_triggered_at.isoformat(),
                    "last_triggered_at": r.last_triggered_at.isoformat(),
                }
            )
    elif scope == "anomalies":
        columns = [
            "id",
            "server_id",
            "detected_at",
            "detector_type",
            "model_version",
            "severity",
            "anomaly_score",
            "reason_codes",
        ]
        rows = (
            await db.execute(
                select(Anomaly).order_by(Anomaly.detected_at.desc()).limit(safe_limit)
            )
        ).scalars().all()
        for r in rows:
            records.append(
                {
                    "id": str(r.id),
                    "server_id": str(r.server_id),
                    "detected_at": r.detected_at.isoformat(),
                    "detector_type": r.detector_type,
                    "model_version": r.model_version or "",
                    "severity": r.severity,
                    "anomaly_score": round(float(r.anomaly_score), 4),
                    "reason_codes": r.reason_codes,
                }
            )
    else:
        columns = [
            "id",
            "slug",
            "opaque_alias",
            "display_name",
            "region",
            "vpn_type",
            "status",
            "last_seen_at",
        ]
        rows = (
            await db.execute(select(Server).order_by(Server.created_at.desc()).limit(safe_limit))
        ).scalars().all()
        for r in rows:
            records.append(
                {
                    "id": str(r.id),
                    "slug": r.slug,
                    "opaque_alias": r.opaque_alias,
                    "display_name": r.display_name,
                    "region": r.region,
                    "vpn_type": r.vpn_type,
                    "status": r.status,
                    "last_seen_at": r.last_seen_at.isoformat() if r.last_seen_at else "",
                }
            )

    if export_format == "json":
        return json.dumps(records, indent=2, ensure_ascii=False), "application/json"

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(columns)
    for rec in records:
        writer.writerow([sanitize_csv_cell(rec.get(col)) for col in columns])
    return buf.getvalue(), "text/csv; charset=utf-8"
