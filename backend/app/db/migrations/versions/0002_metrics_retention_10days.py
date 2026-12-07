"""Reduce TimescaleDB server_metrics retention to 10 days

Revision ID: 0002_metrics_retention_10days
Revises: 0001_phase1_initial
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0002_metrics_retention_10days"
down_revision: Union[str, None] = "0001_phase1_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop existing 30-day retention policy and add 10-day policy
    op.execute(
        "SELECT remove_retention_policy('server_metrics', if_exists => TRUE);"
    )
    op.execute(
        "SELECT add_retention_policy('server_metrics', INTERVAL '10 days', if_not_exists => TRUE);"
    )


def downgrade() -> None:
    op.execute(
        "SELECT remove_retention_policy('server_metrics', if_exists => TRUE);"
    )
    op.execute(
        "SELECT add_retention_policy('server_metrics', INTERVAL '30 days', if_not_exists => TRUE);"
    )
