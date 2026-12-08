"""create outreach table

Revision ID: c3d7f1a2b904
Revises: abc416840cca
Create Date: 2026-12-08 10:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3d7f1a2b904'
down_revision: Union[str, Sequence[str], None] = 'abc416840cca'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'outreach',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('doctor_id', sa.Uuid(), nullable=False),
        sa.Column('current_stage', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('email_status', sa.String(length=32), nullable=False),
        sa.Column('call_status', sa.String(length=32), nullable=False),
        sa.Column('call_outcome', sa.String(length=32), nullable=True),
        sa.Column('errors', sa.JSON(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['doctor_id'], ['doctors.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_outreach_doctor_id'), 'outreach', ['doctor_id'], unique=False)
    op.create_index(op.f('ix_outreach_current_stage'), 'outreach', ['current_stage'], unique=False)
    op.create_index(op.f('ix_outreach_status'), 'outreach', ['status'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_outreach_status'), table_name='outreach')
    op.drop_index(op.f('ix_outreach_current_stage'), table_name='outreach')
    op.drop_index(op.f('ix_outreach_doctor_id'), table_name='outreach')
    op.drop_table('outreach')
