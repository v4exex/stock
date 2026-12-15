"""rn_second_orders (2차 기간예약주문 기록)

Revision ID: d58f2b7e9c14
Revises: c47e9a1d3f58
Create Date: 2026-12-16 09:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd58f2b7e9c14'
down_revision: Union[str, Sequence[str], None] = 'c47e9a1d3f58'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
  op.create_table('rn_second_orders',
    sa.Column('ord_dt', sa.Date(), nullable=False, comment='1차 주문의 주문 일자 (rn_entries.ord_dt)'),
    sa.Column('odno', sa.String(length=10), nullable=False, comment='1차 주문의 주문 번호 (rn_entries.odno)'),
    sa.Column('drop_pct', sa.Integer(), autoincrement=False, nullable=False, comment='zone_price 대비 하락률 (%, 우리 값). 17 · 20 · 23 중 하나'),
    sa.Column('ord_rsvn_qty', sa.BigInteger(), nullable=False, comment='주문 예약 수량 (주). KIS 예약주문조회 응답 ORD_RSVN_QTY'),
    sa.Column('ord_rsvn_unpr', sa.BigInteger(), nullable=False, comment='주문 예약 단가 (원). KIS 예약주문조회 응답 ORD_RSVN_UNPR. zone_price에서 drop_pct만큼 내린 지정가(호가 내림)'),
    sa.Column('rsvn_end_dt', sa.Date(), nullable=False, comment='예약 종료 일자. KIS 예약주문조회 응답 RSVN_END_DT. 1차 체결일 + 보유일/2'),
    sa.Column('rsvn_ord_rcit_dt', sa.Date(), nullable=False, comment='예약 주문 접수 일자. KIS 예약주문조회 응답 RSVN_ORD_RCIT_DT'),
    sa.Column('rsvn_ord_seq', sa.String(length=10), nullable=True, comment='예약 주문 순번. KIS 예약주문 응답 RSVN_ORD_SEQ. 조회 · 취소에 쓴다. 비어 있으면 접수됐는지 모르는 예약 (다시 보내지 않는다)'),
    sa.Column('tot_ccld_qty', sa.BigInteger(), nullable=True, comment='알림을 보낸 누적 체결 수량 (주). KIS 응답 TOT_CCLD_QTY. 이 값보다 늘었을 때만 새로 알린다'),
    sa.Column('tot_ccld_amt', sa.BigInteger(), nullable=True, comment='알림을 보낸 누적 체결 금액 (원). KIS 응답 TOT_CCLD_AMT'),
    sa.Column('cncl_ord_dt', sa.Date(), nullable=True, comment='취소 주문 일자. KIS 예약주문조회 응답 CNCL_ORD_DT. 비어 있으면 취소하지 않음'),
    sa.ForeignKeyConstraint(['ord_dt', 'odno'], ['rn_entries.ord_dt', 'rn_entries.odno'], name='fk_rn_second_orders_entry'),
    sa.PrimaryKeyConstraint('ord_dt', 'odno', 'drop_pct'),
    comment='RN존 2차 기간예약주문 기록 (예약 한 건당 한 줄, 1차 한 건에 최대 세 줄). 중복 예약 방지 · 체결 알림 · 전량 매도 시 예약 취소용'
  )


def downgrade() -> None:
  op.drop_table('rn_second_orders')
