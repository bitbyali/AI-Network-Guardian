"""Set TimescaleDB server_metrics retention policy to 30 days

Revision ID: 0009_metrics_retention_30days
Revises: 0008_widen_resource_max_col
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0009_metrics_retention_30days"
down_revision: Union[str, None] = "0008_widen_resource_max_col"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "SELECT remove_retention_policy('server_metrics', if_exists => TRUE);"
    )
    op.execute(
        "SELECT add_retention_policy('server_metrics', INTERVAL '30 days', if_not_exists => TRUE);"
    )


def downgrade() -> None:
    op.execute(
        "SELECT remove_retention_policy('server_metrics', if_exists => TRUE);"
    )
    op.execute(
        "SELECT add_retention_policy('server_metrics', INTERVAL '10 days', if_not_exists => TRUE);"
    )
