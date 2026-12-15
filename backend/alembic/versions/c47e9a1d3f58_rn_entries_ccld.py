"""rn_entries.tot_ccld_qty · tot_ccld_amt (1차 체결 수량 · 금액)

Revision ID: c47e9a1d3f58
Revises: b81d4e2c6a93
Create Date: 2026-12-15 16:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c47e9a1d3f58'
down_revision: Union[str, Sequence[str], None] = 'b81d4e2c6a93'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
  op.add_column('rn_entries', sa.Column('tot_ccld_qty', sa.BigInteger(), nullable=True,
                comment='총 체결 수량 (주). KIS 일별주문체결조회 응답 TOT_CCLD_QTY. 체결 확인 때 채운다. 2차 금액의 기준'))
  op.add_column('rn_entries', sa.Column('tot_ccld_amt', sa.BigInteger(), nullable=True,
                comment='총 체결 금액 (원). KIS 일별주문체결조회 응답 TOT_CCLD_AMT. 체결 확인 때 채운다. 2차 금액 = 이 값 × 2'))


def downgrade() -> None:
  op.drop_column('rn_entries', 'tot_ccld_amt')
  op.drop_column('rn_entries', 'tot_ccld_qty')
