import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Double, Float, ForeignKey, Index, Integer
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ServerMetric(Base):
    """TimescaleDB hypertable storing strictly Zero-Log operational server telemetry."""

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

    # Network Throughput & Interface Error Counters
    net_rx_bps: Mapped[float] = mapped_column(Double, nullable=False)
    net_tx_bps: Mapped[float] = mapped_column(Double, nullable=False)
    net_rx_pps: Mapped[float] = mapped_column(Double, nullable=False)
    net_tx_pps: Mapped[float] = mapped_column(Double, nullable=False)
    net_err_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    net_drop_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Aggregate Socket State Counts ONLY (Zero-Log: NO client source IPs ever collected)
    sock_established: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sock_syn_recv: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sock_time_wait: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sock_close_wait: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    port_socket_counts: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    # Unprivileged Probes
    tcp_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    tcp_jitter_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    dns_resolve_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Whitelisted Service Health
    service_states: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False, default=dict)
