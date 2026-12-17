"""job_runs (봇 · 서버 작업 실행 기록)

Revision ID: e6a1c3b9d724
Revises: d58f2b7e9c14
Create Date: 2026-12-17 17:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e6a1c3b9d724'
down_revision: Union[str, Sequence[str], None] = 'd58f2b7e9c14'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
  op.create_table('job_runs',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False, comment='일련번호'),
    sa.Column('job', sa.String(length=40), nullable=False, comment='작업 이름 (bot/job_log.py의 JOBS 키. 예: fill_check · second_orders · collect · backup)'),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, comment='시작 시각 (한국 시간)'),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=False, comment='끝난 시각'),
    sa.Column('ok', sa.Boolean(), nullable=False, comment='성공 여부. 예외가 났거나 결과 글이 ⚠️ · ❌로 시작하면 실패'),
    sa.Column('summary', sa.Text(), nullable=True, comment='한 줄 요약 (결과 글의 첫 줄 또는 오류). 알릴 것이 없으면 비어 있다'),
    sa.PrimaryKeyConstraint('id'),
    comment='봇 · 서버 작업 실행 기록 (실행 한 번에 한 줄). 작업 로그의 성공 · 실패 표시용'
  )
  op.create_index('ix_job_runs_job', 'job_runs', ['job'])
  op.create_index('ix_job_runs_started_at', 'job_runs', ['started_at'])


def downgrade() -> None:
  op.drop_index('ix_job_runs_started_at', table_name='job_runs')
  op.drop_index('ix_job_runs_job', table_name='job_runs')
  op.drop_table('job_runs')
