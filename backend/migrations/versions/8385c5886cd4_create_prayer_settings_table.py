"""create prayer_settings table

Revision ID: 8385c5886cd4
Revises: c4a9e2f71b3d
Create Date: 2026-12-08 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8385c5886cd4'
down_revision: Union[str, None] = 'c4a9e2f71b3d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('prayer_settings',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('method', sa.Integer(), nullable=True),
    sa.Column('school', sa.Integer(), nullable=False),
    sa.Column('fajr_offset', sa.Integer(), nullable=False),
    sa.Column('dhuhr_offset', sa.Integer(), nullable=False),
    sa.Column('asr_offset', sa.Integer(), nullable=False),
    sa.Column('maghrib_offset', sa.Integer(), nullable=False),
    sa.Column('isha_offset', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('prayer_settings')
