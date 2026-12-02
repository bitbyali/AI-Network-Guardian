from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.report import FleetReportSummaryResponse
from app.services.report_service import (
    build_fleet_report_summary,
    generate_bounded_export,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary", response_model=FleetReportSummaryResponse)
async def get_reports_summary(
    current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> FleetReportSummaryResponse:
    include_audit = current_user.role in ("admin", "operator")
    return await build_fleet_report_summary(db, include_audit_logs=include_audit)


@router.get("/export")
async def export_reports(
    scope: Literal["alerts", "anomalies", "servers"] = Query(default="alerts"),
    export_format: Literal["json", "csv"] = Query(default="csv", alias="format"),
    limit: int = Query(default=1000, ge=1, le=5000),
    _current_user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    content, media_type = await generate_bounded_export(
        db,
        scope=scope,
        export_format=export_format,
        limit=limit,
    )
    filename = f"ainguard-{scope}-report.{export_format}"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "Pragma": "no-cache",
        },
    )
