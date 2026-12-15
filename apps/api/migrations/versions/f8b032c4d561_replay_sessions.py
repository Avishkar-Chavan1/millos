"""Isolated, tenant-scoped historical replay sessions."""

import sqlalchemy as sa
from alembic import op

revision = "f8b032c4d561"
down_revision = "e7a921b3c450"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "replay_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("dataset_hash", sa.String(64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("settings", sa.JSON(), nullable=False),
        sa.Column("receipts", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_replay_sessions_tenant_id", "replay_sessions", ["tenant_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE replay_sessions ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE replay_sessions FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_scope ON replay_sessions "
            "USING (tenant_id::text = current_setting('millos.tenant_id', true)) "
            "WITH CHECK (tenant_id::text = current_setting('millos.tenant_id', true))"
        )


def downgrade():
    op.drop_table("replay_sessions")
