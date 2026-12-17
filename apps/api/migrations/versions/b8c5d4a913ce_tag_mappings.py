"""Tenant-scoped OPC UA source tag mappings."""

import sqlalchemy as sa
from alembic import op

revision = "b8c5d4a913ce"
down_revision = "a913cc820e44"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tag_mappings",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("gateway_id", sa.Uuid(), sa.ForeignKey("gateways.id"), nullable=False),
        sa.Column("source_tag", sa.String(500), nullable=False),
        sa.Column("section", sa.String(80), nullable=False),
        sa.Column("metric_key", sa.String(100), nullable=False),
        sa.Column("source_unit", sa.String(40), nullable=False),
        sa.Column("target_unit", sa.String(40), nullable=False),
        sa.Column("scale", sa.Numeric(18, 8), nullable=False),
        sa.Column("offset", sa.Numeric(18, 8), nullable=False),
        sa.Column("minimum", sa.Numeric(18, 6), nullable=True),
        sa.Column("maximum", sa.Numeric(18, 6), nullable=True),
        sa.Column("data_type", sa.String(20), nullable=False),
        sa.Column("sampling_seconds", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("tenant_id", "gateway_id", "source_tag"),
    )
    op.create_index("ix_tag_mappings_tenant_id", "tag_mappings", ["tenant_id"])
    op.create_index("ix_tag_mappings_gateway_id", "tag_mappings", ["gateway_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE tag_mappings ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE tag_mappings FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_scope ON tag_mappings "
            "USING (tenant_id::text = current_setting('millos.tenant_id', true)) "
            "WITH CHECK (tenant_id::text = current_setting('millos.tenant_id', true))"
        )


def downgrade():
    op.drop_table("tag_mappings")
