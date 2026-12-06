"""Add shift attribution to production entries.

Revision ID: ad81c4f13b2e
Revises: fc07b3ec9eee
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op

revision = "ad81c4f13b2e"
down_revision = "fc07b3ec9eee"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "production_records",
        sa.Column("shift_label", sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("production_records", "shift_label")
