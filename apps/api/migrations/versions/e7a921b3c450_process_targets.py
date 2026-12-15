"""Tenant-scoped process targets, isolated by data mode."""

import sqlalchemy as sa
from alembic import op

revision = "e7a921b3c450"
down_revision = "d4e8b0c71a92"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "process_targets",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("mode", sa.String(24), nullable=False),
        sa.Column("metric_key", sa.String(100), nullable=False),
        sa.Column("low", sa.Numeric(18, 6), nullable=False),
        sa.Column("high", sa.Numeric(18, 6), nullable=False),
        sa.UniqueConstraint("tenant_id", "mode", "metric_key"),
    )
    op.create_index("ix_process_targets_tenant_id", "process_targets", ["tenant_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE process_targets ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE process_targets FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_scope ON process_targets "
            "USING (tenant_id::text = current_setting('millos.tenant_id', true)) "
            "WITH CHECK (tenant_id::text = current_setting('millos.tenant_id', true))"
        )


def downgrade():
    op.drop_table("process_targets")
