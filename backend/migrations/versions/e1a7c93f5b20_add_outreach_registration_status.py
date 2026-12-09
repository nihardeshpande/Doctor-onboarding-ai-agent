"""add registration_status to outreach

Revision ID: e1a7c93f5b20
Revises: d8f2a1c4e610
Create Date: 2026-12-09 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e1a7c93f5b20'
down_revision: Union[str, Sequence[str], None] = 'd8f2a1c4e610'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "outreach",
        sa.Column("registration_status", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("outreach", "registration_status")
