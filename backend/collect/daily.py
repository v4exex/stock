# 종목 일봉을 받아 DB에 저장한다 (같은 종목·날짜는 덮어쓴다). 사용: uv run python -m collect.daily 005930 20200101
import sys
from datetime import date, datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from database import engine
from kis.daily import fetch_page, fetch_range
from models import DailyPrice

def upsert_rows(session: Session, rows: list[dict]) -> int:
  if not rows:
    return 0
  stmt = insert(DailyPrice).values(rows)
  updates = {c.name: stmt.excluded[c.name] for c in DailyPrice.__table__.columns if not c.primary_key}
  session.execute(stmt.on_conflict_do_update(index_elements=['stck_shrn_iscd', 'stck_bsop_date'], set_=updates))
  return len(rows)

def collect(code: str, start: date, end: date, fetch=fetch_page) -> int:
  rows = fetch_range(code, start, end, fetch=fetch)
  with Session(engine) as session, session.begin():
    return upsert_rows(session, rows)

if __name__ == '__main__':
  code, start_text = sys.argv[1], sys.argv[2]
  start = datetime.strptime(start_text, '%Y%m%d').date()
  print(f'{code} {collect(code, start, date.today())}건 저장')
