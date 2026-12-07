"""Add reporting tables: server_outage_windows & server_resource_max

Revision ID: 0004_reporting_tables
Revises: 0003_remove_socket_columns
Create Date: 2026-12-07
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_reporting_tables"
down_revision: Union[str, None] = "0003_remove_socket_columns"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "server_outage_windows",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "server_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("servers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_sec", sa.Integer(), nullable=True),
        sa.Column(
            "severity",
            sa.String(length=16),
            nullable=False,
            server_default="offline",
        ),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "severity IN ('degraded', 'offline')", name="ck_outage_severity"
        ),
    )
    op.create_index(
        "ix_outage_server_start",
        "server_outage_windows",
        ["server_id", "started_at"],
    )
    op.create_index(
        "ix_outage_server_resolved",
        "server_outage_windows",
        ["server_id", "resolved_at"],
    )

    op.create_table(
        "server_resource_max",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "server_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("servers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("resource", sa.String(length=16), nullable=False),
        sa.Column("max_value", sa.Float(), nullable=False),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("server_alias", sa.String(length=32), nullable=True),
        sa.CheckConstraint(
            "resource IN ('cpu_pct', 'ram_pct', 'disk_pct')", name="ck_resource_max_type"
        ),
    )
    op.create_index(
        "ix_resource_max_server_resource",
        "server_resource_max",
        ["server_id", "resource"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_resource_max_server_resource", table_name="server_resource_max")
    op.drop_table("server_resource_max")
    op.drop_index("ix_outage_server_resolved", table_name="server_outage_windows")
    op.drop_index("ix_outage_server_start", table_name="server_outage_windows")
    op.drop_table("server_outage_windows")
