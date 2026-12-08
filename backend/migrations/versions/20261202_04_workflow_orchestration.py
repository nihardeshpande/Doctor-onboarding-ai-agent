"""Phase 4: LangGraph Workflow Orchestration migration.

Revision ID: 20261202_04_workflow_orchestration
Revises:
Create Date: 2026-12-02 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20261202_04_workflow_orchestration"
down_revision = None  # Will be set by the project maintainer
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add workflow state columns to the outreach table."""

    # Check if the outreach table already exists
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if "outreach" not in tables:
        # Create the outreach table if it doesn't exist
        op.create_table(
            "outreach",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("doctor_id", sa.Uuid(), nullable=False),
            sa.Column("current_stage", sa.String(), nullable=False, server_default="load_doctor"),
            sa.Column("status", sa.String(), nullable=False, server_default="pending"),
            sa.Column("email_status", sa.String(), nullable=False, server_default="pending"),
            sa.Column("call_status", sa.String(), nullable=False, server_default="pending"),
            sa.Column("call_outcome", sa.String(), nullable=True),
            sa.Column("errors", sa.Text(), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["doctor_id"], ["doctors.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        # Add indexes after table creation
        op.create_index(
            op.f("ix_outreach_doctor_id"), "outreach", ["doctor_id"], unique=False
        )
        op.create_index(
            op.f("ix_outreach_current_stage"), "outreach", ["current_stage"], unique=False
        )
        op.create_index(
            op.f("ix_outreach_status"), "outreach", ["status"], unique=False
        )
    else:
        # Table exists - add missing columns
        # Get existing columns
        existing_cols = {col["name"] for col in inspector.get_columns("outreach")}

        # Add columns that don't exist
        if "current_stage" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column(
                    "current_stage",
                    sa.String(),
                    nullable=False,
                    server_default="load_doctor",
                ),
            )
        if "status" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column(
                    "status",
                    sa.String(),
                    nullable=False,
                    server_default="pending",
                ),
            )
        if "email_status" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column(
                    "email_status",
                    sa.String(),
                    nullable=False,
                    server_default="pending",
                ),
            )
        if "call_status" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column(
                    "call_status",
                    sa.String(),
                    nullable=False,
                    server_default="pending",
                ),
            )
        if "call_outcome" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column("call_outcome", sa.String(), nullable=True),
            )
        if "errors" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column("errors", sa.Text(), nullable=True),
            )
        if "completed_at" not in existing_cols:
            op.add_column(
                "outreach",
                sa.Column("completed_at", sa.DateTime(), nullable=True),
            )

        # Create indexes if they don't exist
        existing_indexes = {idx["name"] for idx in inspector.get_indexes("outreach")}
        if "ix_outreach_current_stage" not in existing_indexes:
            op.create_index(
                op.f("ix_outreach_current_stage"), "outreach", ["current_stage"], unique=False
            )
        if "ix_outreach_status" not in existing_indexes:
            op.create_index(
                op.f("ix_outreach_status"), "outreach", ["status"], unique=False
            )
        if "ix_outreach_doctor_id" not in existing_indexes:
            op.create_index(
                op.f("ix_outreach_doctor_id"), "outreach", ["doctor_id"], unique=False
            )


def downgrade() -> None """Remove workflow state columns from the outreach table."""
    # ### commands auto generated by Alembic - please adjust! ###
    # Drop indexes first
    op.drop_index(op.f("ix_outreach_current_stage"), table_name="outreach")
    op.drop_index(op.f("ix_outreach_status"), table_name="outreach")
    op.drop_index(op.f("ix_outreach_doctor_id"), table_name="outreach")

    # Drop columns (reverse order of addition)
    op.drop_column("outreach", "completed_at")
    op.drop_column("outreach", "errors")
    op.drop_column("outreach", "call_outcome")
    op.drop_column("outreach", "call_status")
    op.drop_column("outreach", "email_status")
    op.drop_column("outreach", "status")
    op.drop_column("outreach", "current_stage")

    # Drop table if it was created by this migration (no doctor data to preserve)
    op.drop_table("outreach")