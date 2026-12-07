import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Double, Float, ForeignKey, Index, Integer
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ServerMetric(Base):
    """TimescaleDB hypertable storing strictly Zero-Log operational server telemetry.

    Zero-Log invariant: NO client source IPs, DNS queries, packet payloads, socket
    state aggregates, TCP latency, or packet loss are ever persisted. Only aggregate
    node compute/storage/throughput telemetry is stored.
    """

    __tablename__ = "server_metrics"
    __table_args__ = (
        Index("ix_server_metrics_server_ts_desc", "server_id", "ts"),
    )

    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True, nullable=False)
    server_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("servers.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    # Compute & Storage
    cpu_pct: Mapped[float] = mapped_column(Float, nullable=False)
    load_1m: Mapped[float] = mapped_column(Float, nullable=False)
    ram_pct: Mapped[float] = mapped_column(Float, nullable=False)
    ram_used_mb: Mapped[float] = mapped_column(Float, nullable=False)
    disk_pct: Mapped[float] = mapped_column(Float, nullable=False)
    uptime_sec: Mapped[int] = mapped_column(BigInteger, nullable=False)

    # Network Throughput
    net_rx_bps: Mapped[float] = mapped_column(Double, nullable=False)
    net_tx_bps: Mapped[float] = mapped_column(Double, nullable=False)
    net_rx_pps: Mapped[float] = mapped_column(Double, nullable=False)
    net_tx_pps: Mapped[float] = mapped_column(Double, nullable=False)

    # Whitelisted Service Health
    service_states: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False, default=dict)
