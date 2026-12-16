"""Imports, scoped gateway credentials and process telemetry."""

import sqlalchemy as sa
from alembic import op

revision = "a913cc820e44"
down_revision = "f8b032c4d561"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "data_imports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("filename", sa.String(200), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("rows", sa.JSON(), nullable=False),
        sa.Column("errors", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "gateways",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("mode", sa.String(24), nullable=False),
        sa.Column("metric_keys", sa.JSON(), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "telemetry_samples",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("mode", sa.String(24), nullable=False),
        sa.Column("metric_key", sa.String(100), nullable=False),
        sa.Column("value", sa.Numeric(18, 6), nullable=True),
        sa.Column("unit", sa.String(40), nullable=False),
        sa.Column("quality", sa.String(24), nullable=False),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.UniqueConstraint(
            "tenant_id", "mode", "metric_key", "event_at", name="uq_telemetry_time"
        ),
    )
    op.create_index("ix_telemetry_samples_event_at", "telemetry_samples", ["event_at"])
    for name in ("data_imports", "gateways", "telemetry_samples"):
        op.create_index(f"ix_{name}_tenant_id", name, ["tenant_id"])
        if op.get_bind().dialect.name == "postgresql":
            op.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {name} FORCE ROW LEVEL SECURITY")
            op.execute(
                f"CREATE POLICY tenant_scope ON {name} "
                "USING (tenant_id::text = current_setting('millos.tenant_id', true)) "
                "WITH CHECK (tenant_id::text = current_setting('millos.tenant_id', true))"
            )


def downgrade():
    for name in ("telemetry_samples", "gateways", "data_imports"):
        op.drop_table(name)
