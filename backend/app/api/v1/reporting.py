import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.config import get_settings
from app.db.session import get_db
from app.models.reporting import ServerOutageWindow, ServerResourceMax
from app.models.server import Server
from app.models.user import User
from app.schemas.reporting import (
    FleetHealthReport,
    ServerOutageWindowResponse,
    ServerResourceMaxResponse,
    TelegramOutageReport,
    TelegramResourceMaxReport,
)

router = APIRouter(prefix="/reports", tags=["reporting"])


@router.get("/outages", response_model=list[ServerOutageWindowResponse])
async def list_outages(
    server_id: uuid.UUID | None = Query(default=None),
    resolved: Literal["true", "false", "all"] = Query(default="all"),
    limit: int = Query(default=100, ge=1, le=1000),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[ServerOutageWindowResponse]:
    """لیست بازه‌های قطعی دسترسی سرورها."""
    stmt = select(ServerOutageWindow)
    if server_id is not None:
        stmt = stmt.where(ServerOutageWindow.server_id == server_id)
    if resolved == "true":
        stmt = stmt.where(ServerOutageWindow.resolved_at.is_not(None))
    elif resolved == "false":
        stmt = stmt.where(ServerOutageWindow.resolved_at.is_(None))
    stmt = stmt.order_by(ServerOutageWindow.started_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [ServerOutageWindowResponse.model_validate(r) for r in rows]


@router.get("/resource-maxima", response_model=list[ServerResourceMaxResponse])
async def list_resource_maxima(
    server_id: uuid.UUID | None = Query(default=None),
    resource: Literal["cpu_pct", "ram_pct", "disk_pct", "net_throughput_bps"] | None = Query(
        default=None
    ),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> list[ServerResourceMaxResponse]:
    """لیست حداکثر مقدار منابعی که هر سرور fingerprint کرده است."""
    stmt = select(ServerResourceMax)
    if server_id is not None:
        stmt = stmt.where(ServerResourceMax.server_id == server_id)
    if resource is not None:
        stmt = stmt.where(ServerResourceMax.resource == resource)
    stmt = stmt.order_by(ServerResourceMax.server_id, ServerResourceMax.resource)
    rows = (await db.execute(stmt)).scalars().all()
    return [ServerResourceMaxResponse.model_validate(r) for r in rows]


@router.get("/telegram/outages", response_model=TelegramOutageReport)
async def telegram_outage_report(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> TelegramOutageReport:
    """گزارش قطعی‌ها در ساختاری که ربات تلگرام می‌تواند ingest کند."""
    now = datetime.now(timezone.utc)
    rows = (
        await db.execute(select(ServerOutageWindow).order_by(ServerOutageWindow.started_at.desc()))
    ).scalars().all()

    total_outages = len(rows)
    resolved_outages = sum(1 for r in rows if r.resolved_at is not None)
    ongoing_outages = total_outages - resolved_outages
    total_downtime_sec = sum(int(r.duration_sec or 0) for r in rows)

    return TelegramOutageReport(
        generated_at=now,
        total_outages=total_outages,
        resolved_outages=resolved_outages,
        ongoing_outages=ongoing_outages,
        total_downtime_sec=total_downtime_sec,
        outages=[ServerOutageWindowResponse.model_validate(r) for r in rows],
    )


@router.get("/telegram/resource-maxima", response_model=TelegramResourceMaxReport)
async def telegram_resource_maxima_report(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> TelegramResourceMaxReport:
    """گزارش حداکثر منابع در ساختاری که ربات تلگرام می‌تواند ingest کند."""
    now = datetime.now(timezone.utc)
    rows = (
        await db.execute(select(ServerResourceMax).order_by(ServerResourceMax.server_id))
    ).scalars().all()

    return TelegramResourceMaxReport(
        generated_at=now,
        servers=[ServerResourceMaxResponse.model_validate(r) for r in rows],
    )


@router.get("/telegram/fleet-health", response_model=FleetHealthReport)
async def telegram_fleet_health_report(
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> FleetHealthReport:
    """گزارش سلامت đội سرور برای ربات تلگرام."""
    now = datetime.now(timezone.utc)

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
    degraded_servers = int(
        (
            await db.execute(
                select(func.count()).select_from(Server).where(Server.status == "degraded")
            )
        ).scalar_one()
        or 0
    )
    offline_servers = int(
        (
            await db.execute(
                select(func.count()).select_from(Server).where(Server.status == "offline")
            )
        ).scalar_one()
        or 0
    )

    outage_rows = (
        await db.execute(select(ServerOutageWindow).order_by(ServerOutageWindow.started_at.desc()))
    ).scalars().all()
    resource_rows = (
        await db.execute(select(ServerResourceMax).order_by(ServerResourceMax.server_id))
    ).scalars().all()
    total_downtime = sum(int(r.duration_sec or 0) for r in outage_rows)

    return FleetHealthReport(
        generated_at=now,
        total_servers=total_servers,
        online_servers=online_servers,
        degraded_servers=degraded_servers,
        offline_servers=offline_servers,
        total_outages=len(outage_rows),
        ongoing_outages=sum(1 for r in outage_rows if r.resolved_at is None),
        total_downtime_sec=total_downtime,
        outages=[ServerOutageWindowResponse.model_validate(r) for r in outage_rows],
        resource_maxima=[ServerResourceMaxResponse.model_validate(r) for r in resource_rows],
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
    """باز کردن/بستن پنجره قطعی عند تغییر وضعیت دسترسی سرور."""
    is_down = new_status in ("offline", "degraded")
    was_down = previous_status in ("offline", "degraded")

    if is_down and not was_down:
        # سرورつ dari online به down تغییر کرد → باز کردن_window
        window = ServerOutageWindow(
            server_id=server.id,
            started_at=datetime.now(timezone.utc),
            severity=new_status,
            server_alias=server.opaque_alias,
        )
        db.add(window)
        await db.flush()
    elif not is_down and was_down:
        # سرور از down به online برگشت → بستن آخرین پنجره باز
        res = await db.execute(
            select(ServerOutageWindow)
            .where(ServerOutageWindow.server_id == server.id)
            .where(ServerOutageWindow.resolved_at.is_(None))
            .order_by(ServerOutageWindow.started_at.desc())
        )
        open_window = res.scalar_one_or_none()
        if open_window is not None:
            open_window.resolved_at = datetime.now(timezone.utc)
            delta = open_window.resolved_at - open_window.started_at
            open_window.duration_sec = int(delta.total_seconds())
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
    """بررسی و به‌روزرسانی حداکثر مقدار منابع پایش‌شده.

    منابع:
      cpu_pct, ram_pct, disk_pct: آستانه ۹۰٪ (قابل تنظیم از طریق تنظیمات)
      net_throughput_bps: جهش ۱.۵ برابری نسبت به میانگین ۶۰ دقیقه گذشته
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    net_throughput = net_rx_bps + net_tx_bps

    # Compute rolling 60-minute baseline throughput when sufficient samples exist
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
