"""Track production review and corrections

Revision ID: 7c270b9dd97d
Revises: ad81c4f13b2e
Create Date: 2026-12-08 00:55:56.518272
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7c270b9dd97d"
down_revision: str | None = "ad81c4f13b2e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("production_records") as batch:
        batch.add_column(sa.Column("entered_by", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("approved_by", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_unique_constraint("uq_production_record_tenant_id", ["tenant_id", "id"])
        batch.create_foreign_key(
            "fk_production_record_entered_by_user", "users", ["entered_by"], ["id"]
        )
        batch.create_foreign_key(
            "fk_production_record_approved_by_user", "users", ["approved_by"], ["id"]
        )

    op.execute(
        """
        UPDATE production_records
        SET entered_by = (
            SELECT audit_logs.actor_id
            FROM audit_logs
            WHERE audit_logs.entity_type = 'production_record'
              AND audit_logs.entity_id = production_records.id
              AND audit_logs.action = 'production_record.created'
            ORDER BY audit_logs.occurred_at
            LIMIT 1
        )
        WHERE entered_by IS NULL
        """
    )

    op.create_table(
        "production_record_revisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("record_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=1000), nullable=False),
        sa.Column("before_state", sa.JSON(), nullable=False),
        sa.Column("after_state", sa.JSON(), nullable=False),
        sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name="fk_production_revision_actor_user",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "record_id"],
            ["production_records.tenant_id", "production_records.id"],
            name="fk_production_revision_record_same_tenant",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_production_record_revisions_record_id"),
        "production_record_revisions",
        ["record_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_production_record_revisions_tenant_id"),
        "production_record_revisions",
        ["tenant_id"],
        unique=False,
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE production_record_revisions ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE production_record_revisions FORCE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY tenant_scope ON production_record_revisions "
            "USING (tenant_id::text = current_setting('millos.tenant_id', true)) "
            "WITH CHECK (tenant_id::text = current_setting('millos.tenant_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_scope ON production_record_revisions")
        op.execute("ALTER TABLE production_record_revisions DISABLE ROW LEVEL SECURITY")

    op.drop_index(
        op.f("ix_production_record_revisions_tenant_id"),
        table_name="production_record_revisions",
    )
    op.drop_index(
        op.f("ix_production_record_revisions_record_id"),
        table_name="production_record_revisions",
    )
    op.drop_table("production_record_revisions")

    with op.batch_alter_table("production_records") as batch:
        batch.drop_constraint("fk_production_record_approved_by_user", type_="foreignkey")
        batch.drop_constraint("fk_production_record_entered_by_user", type_="foreignkey")
        batch.drop_constraint("uq_production_record_tenant_id", type_="unique")
        batch.drop_column("approved_at")
        batch.drop_column("approved_by")
        batch.drop_column("entered_by")
