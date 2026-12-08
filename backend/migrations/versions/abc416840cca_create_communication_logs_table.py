"""Create communication_logs table

Revision ID: abc416840cca
Revises: b9b483bd4850
Create Date: 2026-12-02 10:47:55.532579

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'abc416840cca'
down_revision: Union[str, Sequence[str], None] = 'b9b483bd4850'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "communication_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("doctor_id", sa.Uuid(), nullable=False, index=True),
        sa.Column("status", sa.String(length=32), nullable=False, index=True),
        sa.Column("provider_reference", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.String(length=1024), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("current_stage", sa.String(length=64), nullable=False, server_default="email_sent"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), onupdate=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["doctor_id"], ["doctors.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_communication_logs_doctor_id_status_stage",
        "communication_logs",
        ["doctor_id", "status", "current_stage"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        "ix_communication_logs_doctor_id_status_stage",
        table_name="communication_logs",
    )
    op.drop_table("communication_logs")
