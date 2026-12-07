"""Add threshold_crossed_at to server_resource_max and net_throughput_bps resource

Revision ID: 0005_resource_max_threshold
Revises: 0004_reporting_tables
Create Date: 2026-12-07
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_resource_max_threshold"
down_revision: Union[str, None] = "0004_reporting_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "server_resource_max",
        sa.Column("threshold_crossed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.drop_constraint("ck_resource_max_type", "server_resource_max")
    op.create_check_constraint(
        "ck_resource_max_type",
        "server_resource_max",
        "resource IN ('cpu_pct', 'ram_pct', 'disk_pct', 'net_throughput_bps')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_resource_max_type", "server_resource_max")
    op.create_check_constraint(
        "ck_resource_max_type",
        "server_resource_max",
        "resource IN ('cpu_pct', 'ram_pct', 'disk_pct')",
    )
    op.drop_column("server_resource_max", "threshold_crossed_at")
