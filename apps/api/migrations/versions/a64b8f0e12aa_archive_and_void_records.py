"""Archive equipment and void production without deleting history.

Revision ID: a64b8f0e12aa
Revises: 7c270b9dd97d
"""

import sqlalchemy as sa
from alembic import op

revision = "a64b8f0e12aa"
down_revision = "7c270b9dd97d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("equipment") as batch:
        batch.add_column(sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("archived_by", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("archive_reason", sa.String(length=1000), nullable=True))
        batch.create_foreign_key("fk_equipment_archived_by_user", "users", ["archived_by"], ["id"])
    with op.batch_alter_table("production_records") as batch:
        batch.add_column(sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("voided_by", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("void_reason", sa.String(length=1000), nullable=True))
        batch.create_foreign_key("fk_production_voided_by_user", "users", ["voided_by"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("production_records") as batch:
        batch.drop_constraint("fk_production_voided_by_user", type_="foreignkey")
        batch.drop_column("void_reason")
        batch.drop_column("voided_by")
        batch.drop_column("voided_at")
    with op.batch_alter_table("equipment") as batch:
        batch.drop_constraint("fk_equipment_archived_by_user", type_="foreignkey")
        batch.drop_column("archive_reason")
        batch.drop_column("archived_by")
        batch.drop_column("archived_at")
