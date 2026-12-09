# 종목별 거래소 공시 제목을 받아 DB에 저장한다 (같은 공시는 덮어쓴다). 처음 받기와 이어 받기를 같은 명령으로 한다
# 사용: uv run python -m collect.disclosure           → 종목마다 마지막 저장일부터(없으면 2020-01-01부터)
#       uv run python -m collect.disclosure 20200101  → 시작일을 지정 / 005930 같은 종목코드를 뒤에 주면 그 종목만
# 대상 종목은 daily_prices에 일봉이 있는 종목이다
import sys
from datetime import date, datetime

from sqlalchemy import distinct, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from collect.universe import with_throttle_and_retry
from database import engine
from kis.disclosure import fetch_page, fetch_range
from models import DailyPrice, Disclosure

DEFAULT_START = date(2020, 1, 1)

def upsert_rows(session: Session, rows: list[dict]) -> int:
  if not rows:
    return 0
  stmt = insert(Disclosure).values(rows)
  updates = {c.name: stmt.excluded[c.name] for c in Disclosure.__table__.columns if not c.primary_key}
  session.execute(stmt.on_conflict_do_update(index_elements=['cntt_usiq_srno', 'iscd1'], set_=updates))
  return len(rows)

def start_of(last_saved: date | None, override: date | None, default: date = DEFAULT_START) -> date:
  # 받기 시작일. 지정한 날짜 > 마지막 저장일(그날 늦게 올라온 공시까지 받으려고 당일 포함) > 기본 시작일
  return override or last_saved or default

def target_codes(session: Session) -> list[str]:
  return sorted(session.scalars(select(distinct(DailyPrice.stck_shrn_iscd))))

def last_saved_dates(session: Session) -> dict[str, date]:
  query = select(Disclosure.iscd1, func.max(Disclosure.data_dt)).group_by(Disclosure.iscd1)
  return dict(session.execute(query).all())

def collect(code: str, start: date, fetch=fetch_page) -> int:
  rows = fetch_range(code, start, fetch=fetch)
  with Session(engine) as session, session.begin():
    return upsert_rows(session, rows)

def parse_args(args: list[str]) -> tuple[date | None, list[str]]:
  # 8자리 숫자는 시작일, 6자리는 종목코드
  dates = [datetime.strptime(a, '%Y%m%d').date() for a in args if len(a) == 8 and a.isdigit()]
  return (dates[0] if dates else None), [a for a in args if len(a) == 6]

if __name__ == '__main__':
  override, only = parse_args(sys.argv[1:])
  with Session(engine) as session:
    codes, saved = only or target_codes(session), last_saved_dates(session)
  fetch = with_throttle_and_retry(fetch_page)
  for i, code in enumerate(codes, 1):
    print(f'[{i}/{len(codes)}] {code}: {collect(code, start_of(saved.get(code), override), fetch=fetch)}건', flush=True)
