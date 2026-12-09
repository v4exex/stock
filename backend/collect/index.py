# 업종 지수 일봉을 받아 DB에 저장한다 (같은 업종·날짜는 덮어쓴다). 처음 받기와 이어 받기를 같은 명령으로 한다
# 사용: uv run python -m collect.index            → 업종마다 마지막 저장일부터(없으면 2010-01-01부터) 확정 상한까지
#       uv run python -m collect.index 20100101   → 시작일을 지정 (이미 있는 날짜는 덮어쓴다)
import sys
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from collect.universe import with_throttle_and_retry
from database import engine
from kis.index import INDEX_CODES, fetch_page, fetch_range
from kis.market_hours import last_closed_date, now_kst
from models import IndexDailyPrice

DEFAULT_START = date(2010, 1, 1)

def upsert_rows(session: Session, rows: list[dict]) -> int:
  if not rows:
    return 0
  stmt = insert(IndexDailyPrice).values(rows)
  updates = {c.name: stmt.excluded[c.name] for c in IndexDailyPrice.__table__.columns if not c.primary_key}
  session.execute(stmt.on_conflict_do_update(index_elements=['bstp_cls_code', 'stck_bsop_date'], set_=updates))
  return len(rows)

def start_of(last_saved: date | None, override: date | None, default: date = DEFAULT_START) -> date:
  # 받기 시작할 날짜. 지정한 날짜가 있으면 그것, 없으면 마지막 저장일 당일(그날 값이 장중에 저장됐어도 확정 값으로 덮는다), 처음이면 기본 시작일
  return override or last_saved or default

def last_saved_dates() -> dict[str, date]:
  with Session(engine) as session:
    query = select(IndexDailyPrice.bstp_cls_code, func.max(IndexDailyPrice.stck_bsop_date)).group_by(IndexDailyPrice.bstp_cls_code)
    return dict(session.execute(query).all())

def collect(code: str, start: date, end: date, fetch=fetch_page) -> int:
  rows = fetch_range(code, start, end, fetch=fetch)
  with Session(engine) as session, session.begin():
    return upsert_rows(session, rows)

if __name__ == '__main__':
  override = datetime.strptime(sys.argv[1], '%Y%m%d').date() if len(sys.argv) > 1 else None
  cutoff = last_closed_date(now_kst())
  saved = last_saved_dates()
  fetch = with_throttle_and_retry(fetch_page)
  for code in INDEX_CODES:
    start = start_of(saved.get(code), override)
    print(f'{code} {start} ~ {cutoff}: {collect(code, start, cutoff, fetch=fetch)}건 저장', flush=True)
