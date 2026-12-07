"""Remove network probe columns from server_metrics

Revision ID: 0007_remove_net_cols
Revises: 0006_outage_server_alias
Create Date: 2026-12-07
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_remove_net_cols"
down_revision: Union[str, None] = "0006_outage_server_alias"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("server_metrics", "net_err_rate")
    op.drop_column("server_metrics", "net_drop_rate")
    op.drop_column("server_metrics", "tcp_latency_ms")
    op.drop_column("server_metrics", "tcp_jitter_ms")
    op.drop_column("server_metrics", "packet_loss_pct")
    op.drop_column("server_metrics", "dns_resolve_ms")


def downgrade() -> None:
    op.add_column(
        "server_metrics",
        sa.Column("net_err_rate", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "server_metrics",
        sa.Column("net_drop_rate", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "server_metrics",
        sa.Column("tcp_latency_ms", sa.Float(), nullable=True),
    )
    op.add_column(
        "server_metrics",
        sa.Column("tcp_jitter_ms", sa.Float(), nullable=True),
    )
    op.add_column(
        "server_metrics",
        sa.Column("packet_loss_pct", sa.Float(), nullable=True),
    )
    op.add_column(
        "server_metrics",
        sa.Column("dns_resolve_ms", sa.Float(), nullable=True),
    )
