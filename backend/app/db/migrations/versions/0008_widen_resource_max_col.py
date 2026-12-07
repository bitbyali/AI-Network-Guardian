"""Widen server_resource_max.resource column from VARCHAR(16) to VARCHAR(32)

Revision ID: 0008_widen_resource_max_col
Revises: 0007_remove_net_cols
Create Date: 2026-12-07
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_widen_resource_max_col"
down_revision: Union[str, None] = "0007_remove_net_cols"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "server_resource_max",
        "resource",
        existing_type=sa.String(length=16),
        type_=sa.String(length=32),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "server_resource_max",
        "resource",
        existing_type=sa.String(length=32),
        type_=sa.String(length=16),
        existing_nullable=False,
    )
