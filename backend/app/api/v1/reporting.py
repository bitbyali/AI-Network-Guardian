import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.config import get_settings
from app.db.session import get_db
from app.models.metric import ServerMetric
from app.models.reporting import ServerOutageWindow, ServerResourceMax
from app.models.server import Server
from app.models.user import User
from app.schemas.reporting import (
    AnalyticalReportResponse,
    FleetHealthReport,
    ReportThresholds,
    ServerAnalyticalSummary,
    ServerOutageWindowResponse,
    ServerResourceMaxResponse,
    TelegramOutageReport,
    TelegramResourceMaxReport,
)

router = APIRouter(prefix="/reports", tags=["reporting"])

MAX_LOOKBACK_MINUTES = 43_200  # Up to 30 days


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _format_outage_response(
    row: ServerOutageWindow,
    server_map: dict[uuid.UUID, Server],
    now: datetime,
) -> ServerOutageWindowResponse:
    srv = server_map.get(row.server_id)
    started = _ensure_utc(row.started_at)
    resolved = _ensure_utc(row.resolved_at) if row.resolved_at is not None else None
    if row.duration_sec is not None:
        eff_dur = max(0, int(row.duration_sec))
    elif resolved is not None:
        eff_dur = max(0, int((resolved - started).total_seconds()))
    else:
        eff_dur = max(0, int((now - started).total_seconds()))

    return ServerOutageWindowResponse(
        id=row.id,
        server_id=row.server_id,
        server_alias=row.server_alias or (srv.opaque_alias if srv else None),
        server_slug=srv.slug if srv else None,
        server_name=srv.display_name if srv else None,
        started_at=started,
        resolved_at=resolved,
        duration_sec=row.duration_sec,
        effective_duration_sec=eff_dur,
        severity=row.severity,  # type: ignore[arg-type]
        reason=row.reason,
    )


def _format_resource_max_response(
    row: ServerResourceMax,
    server_map: dict[uuid.UUID, Server],
) -> ServerResourceMaxResponse:
    settings = get_settings()
    srv = server_map.get(row.server_id)
    threshold_lookup: dict[str, float | None] = {
        "cpu_pct": settings.RESOURCE_CPU_THRESHOLD_PCT,
        "ram_pct": settings.RESOURCE_RAM_THRESHOLD_PCT,
        "disk_pct": settings.RESOURCE_DISK_THRESHOLD_PCT,
        "net_throughput_bps": None,
    }
    return ServerResourceMaxResponse(
        id=row.id,
        server_id=row.server_id,
        server_alias=row.server_alias or (srv.opaque_alias if srv else None),
        server_slug=srv.slug if srv else None,
        server_name=srv.display_name if srv else None,
        resource=row.resource,  # type: ignore[arg-type]
        max_value=float(row.max_value),
        threshold_value=threshold_lookup.get(row.resource),
        threshold_crossed_at=_ensure_utc(row.threshold_crossed_at)
        if row.threshold_crossed_at is not None
        else None,
        recorded_at=_ensure_utc(row.recorded_at),
    )


async def _load_server_map(db: AsyncSession) -> dict[uuid.UUID, Server]:
    servers = (await db.execute(select(Server))).scalars().all()
    return {s.id: s for s in servers}


@router.get("/summary", response_model=AnalyticalReportResponse)
async def get_analytical_report_summary(
    lookback_minutes: int = Query(default=1440, ge=1, le=MAX_LOOKBACK_MINUTES),
    server_id: uuid.UUID | None = Query(default=None),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> AnalyticalReportResponse:
    """Comprehensive, human-readable analytical report across a configurable time window (up to 30 days)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=lookback_minutes)

    srv_stmt = select(Server).order_by(Server.created_at.asc())
    if server_id is not None:
        srv_stmt = srv_stmt.where(Server.id == server_id)
    servers = list((await db.execute(srv_stmt)).scalars().all())
    server_map = {s.id: s for s in servers}
    target_ids = list(server_map.keys())

    thresholds = ReportThresholds(
        cpu_pct=settings.RESOURCE_CPU_THRESHOLD_PCT,
        ram_pct=settings.RESOURCE_RAM_THRESHOLD_PCT,
        disk_pct=settings.RESOURCE_DISK_THRESHOLD_PCT,
        net_spike_multiplier=settings.RESOURCE_NET_SPIKE_MULTIPLIER,
    )

    if not target_ids:
        return AnalyticalReportResponse(
            generated_at=now,
            lookback_minutes=lookback_minutes,
            window_start=window_start,
            window_end=now,
            health_grade="idle",
            total_servers=0,
            online_servers=0,
            provisioning_servers=0,
            degraded_servers=0,
            offline_servers=0,
            monitored_servers=0,
            total_samples=0,
            fleet_sla_pct=100.0,
            fleet_cpu_avg=0.0,
            fleet_cpu_max=0.0,
            fleet_ram_avg=0.0,
            fleet_ram_max=0.0,
            fleet_disk_avg=0.0,
            fleet_disk_max=0.0,
            total_rx_bytes=0.0,
            total_tx_bytes=0.0,
            total_traffic_bytes=0.0,
            fleet_avg_bandwidth_bps=0.0,
            fleet_peak_bandwidth_bps=0.0,
            total_outages=0,
            ongoing_outages=0,
            resolved_outages=0,
            total_downtime_sec=0,
            thresholds=thresholds,
            servers=[],
            outages=[],
            resource_maxima=[],
        )

    # 1. Aggregate per-server telemetry inside [window_start, now]
    metric_stmt = (
        select(
            ServerMetric.server_id.label("server_id"),
            func.count().label("sample_count"),
            func.avg(ServerMetric.cpu_pct).label("cpu_avg"),
            func.max(ServerMetric.cpu_pct).label("cpu_max"),
            func.avg(ServerMetric.ram_pct).label("ram_avg"),
            func.max(ServerMetric.ram_pct).label("ram_max"),
            func.max(ServerMetric.ram_used_mb).label("ram_used_mb_max"),
            func.avg(ServerMetric.disk_pct).label("disk_avg"),
            func.max(ServerMetric.disk_pct).label("disk_max"),
            func.max(ServerMetric.load_1m).label("load_1m_max"),
            func.max(ServerMetric.uptime_sec).label("uptime_sec"),
            func.sum(ServerMetric.net_rx_bps).label("sum_rx_bps"),
            func.sum(ServerMetric.net_tx_bps).label("sum_tx_bps"),
            func.avg(ServerMetric.net_rx_bps + ServerMetric.net_tx_bps).label("avg_bw_bps"),
            func.max(ServerMetric.net_rx_bps + ServerMetric.net_tx_bps).label("peak_bw_bps"),
        )
        .where(
            ServerMetric.server_id.in_(target_ids),
            ServerMetric.ts >= window_start,
        )
        .group_by(ServerMetric.server_id)
    )
    metric_rows = {
        row["server_id"]: row for row in (await db.execute(metric_stmt)).mappings().all()
    }

    # 2. Load outage windows overlapping [window_start, now]
    outage_stmt = (
        select(ServerOutageWindow)
        .where(
            ServerOutageWindow.server_id.in_(target_ids),
            ServerOutageWindow.started_at <= now,
            or_(
                ServerOutageWindow.resolved_at.is_(None),
                ServerOutageWindow.resolved_at >= window_start,
            ),
        )
        .order_by(ServerOutageWindow.started_at.desc())
    )
    outage_rows = list((await db.execute(outage_stmt)).scalars().all())

    # 3. Load resource maxima for target servers
    maxima_stmt = (
        select(ServerResourceMax)
        .where(ServerResourceMax.server_id.in_(target_ids))
        .order_by(ServerResourceMax.server_id, ServerResourceMax.resource)
    )
    maxima_rows = list((await db.execute(maxima_stmt)).scalars().all())

    outages_by_server: dict[uuid.UUID, list[ServerOutageWindow]] = {sid: [] for sid in target_ids}
    for o in outage_rows:
        outages_by_server.setdefault(o.server_id, []).append(o)

    server_summaries: list[ServerAnalyticalSummary] = []
    sla_values: list[float] = []
    cpu_avgs: list[float] = []
    ram_avgs: list[float] = []
    disk_avgs: list[float] = []
    fleet_cpu_max = 0.0
    fleet_ram_max = 0.0
    fleet_disk_max = 0.0
    total_rx_bytes = 0.0
    total_tx_bytes = 0.0
    fleet_avg_bandwidth_bps = 0.0
    fleet_peak_bandwidth_bps = 0.0
    total_samples = 0
    total_downtime_sec = 0
    any_resource_warning = False

    for srv in servers:
        m = metric_rows.get(srv.id)
        srv_outages = outages_by_server.get(srv.id, [])
        sample_count = int(m["sample_count"] or 0) if m else 0
        total_samples += sample_count

        interval_sec = max(1, int(srv.collection_interval_sec or 10))
        rx_bytes = float(m["sum_rx_bps"] or 0.0) * interval_sec if m else 0.0
        tx_bytes = float(m["sum_tx_bps"] or 0.0) * interval_sec if m else 0.0
        srv_total_bytes = rx_bytes + tx_bytes
        avg_bw = float(m["avg_bw_bps"] or 0.0) if m else 0.0
        peak_bw = float(m["peak_bw_bps"] or 0.0) if m else 0.0

        cpu_avg = round(float(m["cpu_avg"] or 0.0), 2) if m else 0.0
        cpu_max = round(float(m["cpu_max"] or 0.0), 2) if m else 0.0
        ram_avg = round(float(m["ram_avg"] or 0.0), 2) if m else 0.0
        ram_max = round(float(m["ram_max"] or 0.0), 2) if m else 0.0
        ram_mb_max = round(float(m["ram_used_mb_max"] or 0.0), 1) if m else 0.0
        disk_avg = round(float(m["disk_avg"] or 0.0), 2) if m else 0.0
        disk_max = round(float(m["disk_max"] or 0.0), 2) if m else 0.0
        load_max = round(float(m["load_1m_max"] or 0.0), 2) if m else 0.0
        uptime_val = int(m["uptime_sec"]) if (m and m["uptime_sec"] is not None) else None

        # Compute clipped downtime strictly inside [max(window_start, srv.created_at), now]
        srv_created = _ensure_utc(srv.created_at)
        effective_start = max(window_start, srv_created)
        effective_span_sec = max(1.0, (now - effective_start).total_seconds())

        srv_downtime = 0
        has_ongoing = False
        for o in srv_outages:
            o_start = max(_ensure_utc(o.started_at), effective_start)
            o_end = _ensure_utc(o.resolved_at) if o.resolved_at is not None else now
            if o.resolved_at is None:
                has_ongoing = True
            if o_end > o_start:
                srv_downtime += int((o_end - o_start).total_seconds())

        # If server is currently offline/degraded without an outage row yet, reflect time since last_seen_at
        if srv.status in ("offline", "degraded") and not srv_outages and srv.last_seen_at is not None:
            fallback_start = max(_ensure_utc(srv.last_seen_at), effective_start)
            if now > fallback_start:
                srv_downtime += int((now - fallback_start).total_seconds())
                has_ongoing = True

        srv_downtime = min(int(effective_span_sec), srv_downtime)
        total_downtime_sec += srv_downtime

        is_monitored = srv.status != "provisioning" or sample_count > 0 or len(srv_outages) > 0
        sla_pct: float | None = None
        if is_monitored:
            sla_pct = round(max(0.0, min(100.0, 100.0 * (1.0 - srv_downtime / effective_span_sec))), 2)
            sla_values.append(sla_pct)

        if sample_count > 0:
            cpu_avgs.append(cpu_avg)
            ram_avgs.append(ram_avg)
            disk_avgs.append(disk_avg)
            fleet_cpu_max = max(fleet_cpu_max, cpu_max)
            fleet_ram_max = max(fleet_ram_max, ram_max)
            fleet_disk_max = max(fleet_disk_max, disk_max)
            total_rx_bytes += rx_bytes
            total_tx_bytes += tx_bytes
            fleet_avg_bandwidth_bps += avg_bw
            fleet_peak_bandwidth_bps = max(fleet_peak_bandwidth_bps, peak_bw)

        warnings: list[str] = []
        if srv.status == "offline" or has_ongoing:
            warnings.append("offline")
        elif srv.status == "degraded":
            warnings.append("degraded")
        if cpu_max >= settings.RESOURCE_CPU_THRESHOLD_PCT:
            warnings.append("cpu_threshold")
            any_resource_warning = True
        if ram_max >= settings.RESOURCE_RAM_THRESHOLD_PCT:
            warnings.append("ram_threshold")
            any_resource_warning = True
        if disk_max >= settings.RESOURCE_DISK_THRESHOLD_PCT:
            warnings.append("disk_threshold")
            any_resource_warning = True

        server_summaries.append(
            ServerAnalyticalSummary(
                server_id=srv.id,
                slug=srv.slug,
                display_name=srv.display_name,
                opaque_alias=srv.opaque_alias,
                region=srv.region,
                vpn_type=srv.vpn_type,
                status=srv.status,  # type: ignore[arg-type]
                last_seen_at=_ensure_utc(srv.last_seen_at) if srv.last_seen_at else None,
                uptime_sec=uptime_val,
                sample_count=sample_count,
                sla_uptime_pct=sla_pct,
                cpu_avg=cpu_avg,
                cpu_max=cpu_max,
                ram_avg=ram_avg,
                ram_max=ram_max,
                ram_used_mb_max=ram_mb_max,
                disk_avg=disk_avg,
                disk_max=disk_max,
                load_1m_max=load_max,
                rx_bytes=round(rx_bytes, 1),
                tx_bytes=round(tx_bytes, 1),
                total_bytes=round(srv_total_bytes, 1),
                avg_bandwidth_bps=round(avg_bw, 1),
                peak_bandwidth_bps=round(peak_bw, 1),
                outage_count=len(srv_outages),
                ongoing_outage=has_ongoing,
                downtime_sec=srv_downtime,
                warnings=warnings,
            )
        )

    online_count = sum(1 for s in servers if s.status == "online")
    prov_count = sum(1 for s in servers if s.status == "provisioning")
    deg_count = sum(1 for s in servers if s.status == "degraded")
    off_count = sum(1 for s in servers if s.status == "offline")

    ongoing_outages = sum(1 for o in outage_rows if o.resolved_at is None)
    total_outages = len(outage_rows)
    resolved_outages = total_outages - ongoing_outages

    fleet_sla = round(sum(sla_values) / len(sla_values), 2) if sla_values else 100.0
    fleet_cpu_avg = round(sum(cpu_avgs) / len(cpu_avgs), 2) if cpu_avgs else 0.0
    fleet_ram_avg = round(sum(ram_avgs) / len(ram_avgs), 2) if ram_avgs else 0.0
    fleet_disk_avg = round(sum(disk_avgs) / len(disk_avgs), 2) if disk_avgs else 0.0

    if off_count > 0 or ongoing_outages > 0 or (sla_values and fleet_sla < 95.0):
        health_grade: Literal["healthy", "warning", "critical", "idle"] = "critical"
    elif deg_count > 0 or any_resource_warning or (sla_values and fleet_sla < 99.0):
        health_grade = "warning"
    elif not sla_values and total_samples == 0:
        health_grade = "idle"
    else:
        health_grade = "healthy"

    # Sort servers: active/monitored with highest traffic first, provisioning last
    server_summaries.sort(
        key=lambda item: (item.status == "provisioning", -item.total_bytes, item.slug)
    )

    return AnalyticalReportResponse(
        generated_at=now,
        lookback_minutes=lookback_minutes,
        window_start=window_start,
        window_end=now,
        health_grade=health_grade,
        total_servers=len(servers),
        online_servers=online_count,
        provisioning_servers=prov_count,
        degraded_servers=deg_count,
        offline_servers=off_count,
        monitored_servers=len(sla_values),
        total_samples=total_samples,
        fleet_sla_pct=fleet_sla,
        fleet_cpu_avg=fleet_cpu_avg,
        fleet_cpu_max=fleet_cpu_max,
        fleet_ram_avg=fleet_ram_avg,
        fleet_ram_max=fleet_ram_max,
        fleet_disk_avg=fleet_disk_avg,
        fleet_disk_max=fleet_disk_max,
        total_rx_bytes=round(total_rx_bytes, 1),
        total_tx_bytes=round(total_tx_bytes, 1),
        total_traffic_bytes=round(total_rx_bytes + total_tx_bytes, 1),
        fleet_avg_bandwidth_bps=round(fleet_avg_bandwidth_bps, 1),
        fleet_peak_bandwidth_bps=round(fleet_peak_bandwidth_bps, 1),
        total_outages=total_outages,
        ongoing_outages=ongoing_outages,
        resolved_outages=resolved_outages,
        total_downtime_sec=total_downtime_sec,
        thresholds=thresholds,
        servers=server_summaries,
        outages=[_format_outage_response(o, server_map, now) for o in outage_rows[:100]],
        resource_maxima=[_format_resource_max_response(r, server_map) for r in maxima_rows],
    )


@router.get("/outages", response_model=list[ServerOutageWindowResponse])
async def list_outages(
    server_id: uuid.UUID | None = Query(default=None),
    resolved: Literal["true", "false", "all"] = Query(default="all"),
    limit: int = Query(default=100, ge=1, le=1000),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[ServerOutageWindowResponse]:
    """لیست بازه‌های قطعی دسترسی سرورها."""
    now = datetime.now(timezone.utc)
    server_map = await _load_server_map(db)
    stmt = select(ServerOutageWindow)
    if server_id is not None:
        stmt = stmt.where(ServerOutageWindow.server_id == server_id)
    if resolved == "true":
        stmt = stmt.where(ServerOutageWindow.resolved_at.is_not(None))
    elif resolved == "false":
        stmt = stmt.where(ServerOutageWindow.resolved_at.is_(None))
    stmt = stmt.order_by(ServerOutageWindow.started_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [_format_outage_response(r, server_map, now) for r in rows]


@router.get("/resource-maxima", response_model=list[ServerResourceMaxResponse])
async def list_resource_maxima(
    server_id: uuid.UUID | None = Query(default=None),
    resource: Literal["cpu_pct", "ram_pct", "disk_pct", "net_throughput_bps"] | None = Query(
        default=None
    ),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[ServerResourceMaxResponse]:
    """لیست حداکثر مقدار منابعی که هر سرور ثبت کرده است."""
    server_map = await _load_server_map(db)
    stmt = select(ServerResourceMax)
    if server_id is not None:
        stmt = stmt.where(ServerResourceMax.server_id == server_id)
    if resource is not None:
        stmt = stmt.where(ServerResourceMax.resource == resource)
    stmt = stmt.order_by(ServerResourceMax.server_id, ServerResourceMax.resource)
    rows = (await db.execute(stmt)).scalars().all()
    return [_format_resource_max_response(r, server_map) for r in rows]


@router.get("/telegram/outages", response_model=TelegramOutageReport)
async def telegram_outage_report(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> TelegramOutageReport:
    """گزارش قطعی‌ها در ساختاری که ربات تلگرام می‌تواند ingest کند."""
    now = datetime.now(timezone.utc)
    server_map = await _load_server_map(db)
    rows = (
        await db.execute(select(ServerOutageWindow).order_by(ServerOutageWindow.started_at.desc()))
    ).scalars().all()

    formatted = [_format_outage_response(r, server_map, now) for r in rows]
    total_outages = len(formatted)
    resolved_outages = sum(1 for r in formatted if r.resolved_at is not None)
    ongoing_outages = total_outages - resolved_outages
    total_downtime_sec = sum(r.effective_duration_sec for r in formatted)

    return TelegramOutageReport(
        generated_at=now,
        total_outages=total_outages,
        resolved_outages=resolved_outages,
        ongoing_outages=ongoing_outages,
        total_downtime_sec=total_downtime_sec,
        outages=formatted,
    )


@router.get("/telegram/resource-maxima", response_model=TelegramResourceMaxReport)
async def telegram_resource_maxima_report(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> TelegramResourceMaxReport:
    """گزارش حداکثر منابع در ساختاری که ربات تلگرام می‌تواند ingest کند."""
    now = datetime.now(timezone.utc)
    server_map = await _load_server_map(db)
    rows = (
        await db.execute(select(ServerResourceMax).order_by(ServerResourceMax.server_id))
    ).scalars().all()

    return TelegramResourceMaxReport(
        generated_at=now,
        servers=[_format_resource_max_response(r, server_map) for r in rows],
    )


@router.get("/telegram/fleet-health", response_model=FleetHealthReport)
async def telegram_fleet_health_report(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> FleetHealthReport:
    """گزارش سلامت ناوگان سرور برای ربات تلگرام."""
    now = datetime.now(timezone.utc)
    server_map = await _load_server_map(db)
    servers = list(server_map.values())

    total_servers = len(servers)
    online_servers = sum(1 for s in servers if s.status == "online")
    provisioning_servers = sum(1 for s in servers if s.status == "provisioning")
    degraded_servers = sum(1 for s in servers if s.status == "degraded")
    offline_servers = sum(1 for s in servers if s.status == "offline")

    outage_rows = (
        await db.execute(select(ServerOutageWindow).order_by(ServerOutageWindow.started_at.desc()))
    ).scalars().all()
    resource_rows = (
        await db.execute(select(ServerResourceMax).order_by(ServerResourceMax.server_id))
    ).scalars().all()

    formatted_outages = [_format_outage_response(r, server_map, now) for r in outage_rows]
    total_downtime = sum(r.effective_duration_sec for r in formatted_outages)

    return FleetHealthReport(
        generated_at=now,
        total_servers=total_servers,
        online_servers=online_servers,
        provisioning_servers=provisioning_servers,
        degraded_servers=degraded_servers,
        offline_servers=offline_servers,
        total_outages=len(formatted_outages),
        ongoing_outages=sum(1 for r in formatted_outages if r.resolved_at is None),
        total_downtime_sec=total_downtime,
        outages=formatted_outages,
        resource_maxima=[_format_resource_max_response(r, server_map) for r in resource_rows],
    )


# ---------------------------------------------------------------------------
# Internal helpers used by the ingestion path to track outages & maxima
# ---------------------------------------------------------------------------


async def _update_outage_window(
    db: AsyncSession,
    server: Server,
    previous_status: str | None,
    new_status: str,
) -> None:
    """باز کردن/بستن پنجره قطعی هنگام تغییر وضعیت دسترسی سرور."""
    is_down = new_status in ("offline", "degraded")
    was_down = previous_status in ("offline", "degraded")

    if is_down and not was_down:
        window = ServerOutageWindow(
            server_id=server.id,
            started_at=datetime.now(timezone.utc),
            severity=new_status,
            server_alias=server.opaque_alias,
        )
        db.add(window)
        await db.flush()
    elif not is_down and was_down:
        res = await db.execute(
            select(ServerOutageWindow)
            .where(ServerOutageWindow.server_id == server.id)
            .where(ServerOutageWindow.resolved_at.is_(None))
            .order_by(ServerOutageWindow.started_at.desc())
        )
        open_window = res.scalar_one_or_none()
        if open_window is not None:
            open_window.resolved_at = datetime.now(timezone.utc)
            delta = _ensure_utc(open_window.resolved_at) - _ensure_utc(open_window.started_at)
            open_window.duration_sec = max(0, int(delta.total_seconds()))
            await db.flush()


async def _update_resource_maxima(
    db: AsyncSession,
    server: Server,
    cpu_pct: float,
    ram_pct: float,
    disk_pct: float,
    net_rx_bps: float,
    net_tx_bps: float,
) -> None:
    """بررسی و به‌روزرسانی حداکثر مقدار منابع پایش‌شده."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    net_throughput = net_rx_bps + net_tx_bps

    since_60m = now - timedelta(minutes=60)
    avg_row = (
        await db.execute(
            text(
                """
                SELECT COUNT(*) AS cnt, AVG(net_rx_bps + net_tx_bps) AS avg_bps
                FROM server_metrics
                WHERE server_id = :sid AND ts >= :since_ts
                """
            ),
            {"sid": server.id, "since_ts": since_60m},
        )
    ).mappings().first()

    net_spike_threshold: float | None = None
    if avg_row and int(avg_row["cnt"] or 0) >= 6 and float(avg_row["avg_bps"] or 0.0) > 0.0:
        net_spike_threshold = float(avg_row["avg_bps"]) * settings.RESOURCE_NET_SPIKE_MULTIPLIER

    resources: dict[str, tuple[float, float | None]] = {
        "cpu_pct": (cpu_pct, settings.RESOURCE_CPU_THRESHOLD_PCT),
        "ram_pct": (ram_pct, settings.RESOURCE_RAM_THRESHOLD_PCT),
        "disk_pct": (disk_pct, settings.RESOURCE_DISK_THRESHOLD_PCT),
        "net_throughput_bps": (net_throughput, net_spike_threshold),
    }

    existing_rows = (
        await db.execute(
            select(ServerResourceMax).where(ServerResourceMax.server_id == server.id)
        )
    ).scalars().all()
    existing_by_resource = {row.resource: row for row in existing_rows}

    for resource, (value, threshold_val) in resources.items():
        existing = existing_by_resource.get(resource)
        crossed_now = threshold_val is not None and value >= threshold_val
        if existing is None:
            db.add(
                ServerResourceMax(
                    server_id=server.id,
                    resource=resource,
                    max_value=value,
                    threshold_crossed_at=now if crossed_now else None,
                    recorded_at=now,
                    server_alias=server.opaque_alias,
                )
            )
        else:
            if value > existing.max_value:
                existing.max_value = value
                existing.recorded_at = now
                existing.server_alias = server.opaque_alias
            if crossed_now and existing.threshold_crossed_at is None:
                existing.threshold_crossed_at = now
