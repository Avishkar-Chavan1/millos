"""Explicitly link a handover action to a breakdown in the same mill."""

import sqlalchemy as sa
from alembic import op

revision = "d4e8b0c71a92"
down_revision = "a64b8f0e12aa"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("shift_reports") as batch:
        batch.add_column(sa.Column("related_breakdown_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_shift_report_breakdown_same_tenant",
            "breakdowns",
            ["tenant_id", "related_breakdown_id"],
            ["tenant_id", "id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("shift_reports") as batch:
        batch.drop_constraint("fk_shift_report_breakdown_same_tenant", type_="foreignkey")
        batch.drop_column("related_breakdown_id")
