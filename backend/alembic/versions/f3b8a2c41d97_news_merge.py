"""news · news_providers (한투 뉴스 + 빅카인즈를 한 테이블로) + news_titles 데이터 옮기기

spec/06 "뉴스 테이블 합치기". news_titles는 지우지 않는다(며칠 확인한 뒤 2차 마이그레이션에서 지운다)
데이터 이동도 여기서 한다: 서버에서 upgrade하면 서버 자기 데이터가 옮겨진다

Revision ID: f3b8a2c41d97
Revises: e6a1c3b9d724
Create Date: 2026-12-18 15:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'f3b8a2c41d97'
down_revision: Union[str, Sequence[str], None] = 'e6a1c3b9d724'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# 언론사: 띄어쓰기를 뺀 이름이 같으면 한 줄. 이름마다 가장 많이 쓰인 표기 · 한투 코드를 고른다 (이데일리는 4 · O)
COPY_PROVIDERS = """
insert into news_providers (name, kis_code)
select dorg, news_ofer_entp_code from (
  select dorg, news_ofer_entp_code,
         row_number() over (partition by replace(dorg, ' ', '') order by count(*) desc, news_ofer_entp_code) as rn
  from news_titles where dorg is not null
  group by dorg, news_ofer_entp_code
) t where rn = 1
"""

COPY_NEWS = """
insert into news (source, source_id, stck_shrn_iscd, provider_id, data_dt, data_tm, title)
select 'kis', n.cntt_usiq_srno, n.iscd1, p.id, n.data_dt, n.data_tm, n.hts_pbnt_titl_cntt
from news_titles n
left join news_providers p on replace(p.name, ' ', '') = replace(n.dorg, ' ', '')
"""

# 되돌릴 때: upgrade 뒤에 새로 쌓인 한투 기사를 news_titles로 돌려놓는다 (빅카인즈 기사는 news_titles에 자리가 없어 버린다)
RESTORE_KIS = """
insert into news_titles (cntt_usiq_srno, iscd1, news_ofer_entp_code, data_dt, data_tm, hts_pbnt_titl_cntt, dorg)
select n.source_id, n.stck_shrn_iscd, coalesce(p.kis_code, ''), n.data_dt, n.data_tm, n.title, p.name
from news n left join news_providers p on p.id = n.provider_id
where n.source = 'kis'
on conflict (cntt_usiq_srno, iscd1) do nothing
"""


def upgrade() -> None:
  op.create_table('news_providers',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='일련번호'),
    sa.Column('name', sa.String(length=40), nullable=False, comment='언론사 이름 (처음 들어온 표기 그대로)'),
    sa.Column('kis_code', sa.String(length=2), nullable=True, comment='한투 뉴스 제공 업체 코드 news_ofer_entp_code (이데일리는 4 · O 두 개가 와서 많이 쓰인 4). 빅카인즈에만 있는 언론사는 비어 있다'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name'),
    comment='뉴스 제공 업체(언론사). news.provider_id가 가리킨다'
  )
  op.create_table('news',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False, comment='일련번호'),
    sa.Column('source', sa.String(length=10), nullable=False, comment='출처: kis(한투 뉴스) · bigkinds(빅카인즈 엑셀)'),
    sa.Column('source_id', sa.String(length=40), nullable=False, comment='출처의 기사 번호 (한투 cntt_usiq_srno · 빅카인즈 뉴스 식별자)'),
    sa.Column('stck_shrn_iscd', sa.String(length=12), nullable=False, comment='종목코드 (KRX 6자리. 한투는 조회한 종목, 빅카인즈는 제목에서 찾은 종목)'),
    sa.Column('provider_id', sa.Integer(), nullable=True, comment='언론사 (news_providers.id)'),
    sa.Column('data_dt', sa.Date(), nullable=False, comment='작성 일자'),
    sa.Column('data_tm', sa.String(length=6), nullable=True, comment='작성 시간 (HHMMSS). 빅카인즈는 뉴스 식별자 가운데에서 꺼낸다'),
    sa.Column('title', sa.Text(), nullable=False, comment='기사 제목'),
    sa.Column('byline', sa.String(length=200), nullable=True, comment='기고자 (빅카인즈만, 한투는 비어 있다)'),
    sa.Column('url', sa.Text(), nullable=True, comment='원문 주소 (빅카인즈만, 한투는 비어 있다)'),
    sa.ForeignKeyConstraint(['provider_id'], ['news_providers.id']),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source', 'source_id', 'stck_shrn_iscd', name='uq_news_source_item'),
    comment='종목별 기사 제목 (한투 뉴스 + 빅카인즈). 테마 · 재료 · 상승 이유 요약용. 기법과 상관없이 모두 함께 쓴다'
  )
  op.create_index('ix_news_code_date', 'news', ['stck_shrn_iscd', 'data_dt'], unique=False)
  op.execute(COPY_PROVIDERS)
  op.execute(COPY_NEWS)


def downgrade() -> None:
  op.execute(RESTORE_KIS)
  op.drop_index('ix_news_code_date', table_name='news')
  op.drop_table('news')
  op.drop_table('news_providers')
