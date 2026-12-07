"""Remove socket state columns from server_metrics (Zero-Log: no socket state persisted)

Revision ID: 0003_remove_socket_columns
Revises: 0002_metrics_retention_10days
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0003_remove_socket_columns"
down_revision: Union[str, None] = "0002_metrics_retention_10days"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("server_metrics", "sock_established")
    op.drop_column("server_metrics", "sock_syn_recv")
    op.drop_column("server_metrics", "sock_time_wait")
    op.drop_column("server_metrics", "sock_close_wait")
    op.drop_column("server_metrics", "port_socket_counts")


def downgrade() -> None:
    import sqlalchemy as sa
    from sqlalchemy.dialects import postgresql

    op.add_column(
        "server_metrics",
        sa.Column("sock_established", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "server_metrics",
        sa.Column("sock_syn_recv", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "server_metrics",
        sa.Column("sock_time_wait", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "server_metrics",
        sa.Column("sock_close_wait", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "server_metrics",
        sa.Column(
            "port_socket_counts",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
