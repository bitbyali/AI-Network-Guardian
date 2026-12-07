"""Add server_alias to server_outage_windows for reporting convenience

Revision ID: 0006_outage_server_alias
Revises: 0005_resource_max_threshold
Create Date: 2026-12-07
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_outage_server_alias"
down_revision: Union[str, None] = "0005_resource_max_threshold"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "server_outage_windows",
        sa.Column("server_alias", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("server_outage_windows", "server_alias")
