import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ServerOutageWindow(Base):
    """بازه قطعی دسترسی (outage window) یک سرور: از زمان X تا زمان Y.

    هر بار وضعیت یک سرور از `online` به `offline` یا `degraded` تغییر کند، یک بازه باز می‌شود.
    وقتی سرور به `online` برگردد، آخرین بازه باز همان سرور بسته می‌شود و پایان و مدت ثبت می‌گردد.
    """

    __tablename__ = "server_outage_windows"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('degraded', 'offline')", name="ck_outage_severity"
        ),
        Index("ix_outage_server_start", "server_id", "started_at"),
        Index("ix_outage_server_resolved", "server_id", "resolved_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    server_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("servers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="offline")
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    server_alias: Mapped[str | None] = mapped_column(String(32), nullable=True)


class ServerResourceMax(Base):
    """بیشترین مقدار منابعی که یک سرور در یک بازه زمانی مشخص fingerprint کرده است.

    برای هر سرور و هر وسيلة (cpu_pct, ram_pct, disk_pct, net_throughput_bps)
    بزرگترین مقدار مشاهد شده و زمان عبور از آستانه ثبت می‌شود.
    """

    __tablename__ = "server_resource_max"
    __table_args__ = (
        CheckConstraint(
            "resource IN ('cpu_pct', 'ram_pct', 'disk_pct', 'net_throughput_bps')",
            name="ck_resource_max_type",
        ),
        Index("ix_resource_max_server_resource", "server_id", "resource", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    server_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("servers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resource: Mapped[str] = mapped_column(String(32), nullable=False)
    max_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_crossed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    server_alias: Mapped[str | None] = mapped_column(String(32), nullable=True)
