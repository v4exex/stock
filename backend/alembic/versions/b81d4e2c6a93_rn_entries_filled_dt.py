"""rn_entries.filled_dt (1차 체결일)

Revision ID: b81d4e2c6a93
Revises: a3c91e5b7d20
Create Date: 2026-12-15 15:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b81d4e2c6a93'
down_revision: Union[str, Sequence[str], None] = 'a3c91e5b7d20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COMMENT = '1차 체결일 (우리 값). 비어 있으면 체결 전이거나 아직 확인하지 못함. 보유 만기(체결일 + hold_days) · 2차 허용 기간(체결일 + 보유일/2)의 기준'


def upgrade() -> None:
  op.add_column('rn_entries', sa.Column('filled_dt', sa.Date(), nullable=True, comment=COMMENT))


def downgrade() -> None:
  op.drop_column('rn_entries', 'filled_dt')
