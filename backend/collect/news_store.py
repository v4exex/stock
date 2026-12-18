# news · news_providers 저장 (spec/06 "뉴스 테이블 합치기"). 한투 수집기와 빅카인즈 임포터가 함께 쓴다
# 기사 행은 news 컬럼 이름 그대로의 dict에 언론사 이름(provider_name)과 한투 코드(kis_code)를 곁들여 받는다
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from collect.disclosure import chunks
from models import News, NewsProvider

NEWS_COLUMNS = ('source', 'source_id', 'stck_shrn_iscd', 'data_dt', 'data_tm', 'title', 'byline', 'url')
UPDATE_COLUMNS = ('provider_id', 'data_dt', 'data_tm', 'title', 'byline', 'url')

def name_key(name: str) -> str:
  # 띄어쓰기만 다른 언론사 이름을 같은 것으로 본다 ('아시아 경제' = '아시아경제')
  return name.replace(' ', '')

def load_providers(session: Session) -> dict[str, int]:
  return {name_key(name): pid for pid, name in session.execute(select(NewsProvider.id, NewsProvider.name))}

def missing_providers(rows: list[dict], known: dict[str, int]) -> dict[str, dict]:
  # 아직 없는 언론사: 이름 키 → {name, kis_code} (처음 나온 표기 · 코드). 순수 함수
  missing: dict[str, dict] = {}
  for r in rows:
    name = r.get('provider_name')
    if name and name_key(name) not in known and name_key(name) not in missing:
      missing[name_key(name)] = {'name': name, 'kis_code': r.get('kis_code')}
  return missing

def ensure_providers(session: Session, rows: list[dict]) -> dict[str, int]:
  # 없는 언론사를 넣고 이름 키 → id를 돌려준다
  known = load_providers(session)
  new = list(missing_providers(rows, known).values())
  if new:
    session.execute(insert(NewsProvider).values(new).on_conflict_do_nothing(index_elements=['name']))
    known = load_providers(session)
  return known

def to_news_values(row: dict, providers: dict[str, int]) -> dict:
  # 저장할 값만 남기고 언론사 이름을 id로 바꾼다. 순수 함수
  name = row.get('provider_name')
  return {**{c: row.get(c) for c in NEWS_COLUMNS}, 'provider_id': providers.get(name_key(name)) if name else None}

def upsert_chunk(session: Session, values: list[dict]) -> None:
  stmt = insert(News).values(values)
  updates = {c: stmt.excluded[c] for c in UPDATE_COLUMNS}
  session.execute(stmt.on_conflict_do_update(constraint='uq_news_source_item', set_=updates))

def unique_rows(values: list[dict]) -> list[dict]:
  # 한 번에 넣는 묶음 안에 같은 (출처, 번호, 종목)이 두 번 있으면 on conflict가 실패하므로 뒤의 것만 남긴다. 순수 함수
  return list({(v['source'], v['source_id'], v['stck_shrn_iscd']): v for v in values}.values())

def save_news(session: Session, rows: list[dict]) -> int:
  providers = ensure_providers(session, rows)
  values = unique_rows([to_news_values(r, providers) for r in rows])
  for part in chunks(values):
    upsert_chunk(session, part)
  return len(values)

def last_saved_dates(session: Session, source: str) -> dict[str, object]:
  # 출처 하나의 종목별 마지막 저장일
  query = (select(News.stck_shrn_iscd, func.max(News.data_dt)).where(News.source == source)
           .group_by(News.stck_shrn_iscd))
  return {code: last for code, last in session.execute(query).all()}
