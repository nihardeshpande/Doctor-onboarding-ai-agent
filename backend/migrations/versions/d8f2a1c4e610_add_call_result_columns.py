"""add call result columns to communication_logs

Revision ID: d8f2a1c4e610
Revises: c3d7f1a2b904
Create Date: 2026-12-08 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd8f2a1c4e610'
down_revision: Union[str, Sequence[str], None] = 'c3d7f1a2b904'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "communication_logs",
        sa.Column("channel", sa.String(length=16), nullable=False, server_default="email"),
    )
    op.add_column(
        "communication_logs",
        sa.Column("outcome", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "communication_logs",
        sa.Column("content_or_summary", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("communication_logs", "content_or_summary")
    op.drop_column("communication_logs", "outcome")
    op.drop_column("communication_logs", "channel")
