import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Server(Base):
    __tablename__ = "servers"
    __table_args__ = (
        CheckConstraint(
            "vpn_type IN ('pasarguard', 'xray', 'wireguard', 'openvpn', 'linux')",
            name="ck_servers_vpn_type",
        ),
        CheckConstraint(
            "status IN ('provisioning', 'online', 'degraded', 'offline')",
            name="ck_servers_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    opaque_alias: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    endpoint_host: Mapped[str] = mapped_column(String(255), nullable=False)
    region: Mapped[str] = mapped_column(String(32), nullable=False, default="eu")
    vpn_type: Mapped[str] = mapped_column(String(32), nullable=False, default="linux")
    secret_key_hash_enc: Mapped[str] = mapped_column(Text, nullable=False)
    allowed_services: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    collection_interval_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="provisioning")
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def to_anonymized_context(self) -> dict[str, Any]:
        """Safe representation stripped of real hostnames/IPs for external LLM analysis."""
        return {
            "alias": self.opaque_alias,
            "region": self.region,
            "vpn_type": self.vpn_type,
            "status": self.status,
        }
