# 종목별 투자자 순매수 일별(외국인 · 기관계 · 개인)을 받아 DB에 저장한다 (같은 종목·날짜는 덮어쓴다). 처음 받기와 이어 받기를 같은 명령으로 한다
# 사용: uv run python -m collect.investor            → 종목마다 마지막 저장일부터(없으면 그 종목 일봉이 시작된 날부터) 확정 상한까지
#       uv run python -m collect.investor 20200101   → 시작일을 지정 / 005930 같은 종목코드를 뒤에 주면 그 종목만
# 대상 종목은 daily_prices에 일봉이 있는 종목이다. 마지막 저장일 당일부터 다시 받아 덮어쓰므로 장 마감 직후 잠정값이 다음 실행에서 확정값으로 바뀐다
import sys
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from collect.universe import run, with_throttle_and_retry
from database import engine
from kis.investor import fetch_page, fetch_range
from kis.market_hours import last_closed_date, now_kst
from models import DailyPrice, InvestorDailyTrade

CHUNK_SIZE = 5000  # 한 번에 넣는 행 수. 8컬럼 × 행 수가 PostgreSQL 파라미터 한도(65,535)를 넘으면 안 된다

def chunks(rows: list[dict], size: int = CHUNK_SIZE) -> list[list[dict]]:
  return [rows[i:i + size] for i in range(0, len(rows), size)]

def upsert_chunk(session: Session, rows: list[dict]) -> None:
  stmt = insert(InvestorDailyTrade).values(rows)
  updates = {c.name: stmt.excluded[c.name] for c in InvestorDailyTrade.__table__.columns if not c.primary_key}
  session.execute(stmt.on_conflict_do_update(index_elements=['stck_shrn_iscd', 'stck_bsop_date'], set_=updates))

def upsert_rows(session: Session, rows: list[dict]) -> int:
  for part in chunks(rows):
    upsert_chunk(session, part)
  return len(rows)

def start_of(last_saved: date | None, first_daily: date, override: date | None) -> date:
  # 받기 시작일. 지정한 날짜 > 마지막 저장일(당일 포함) > 그 종목 일봉이 시작된 날 (상장 전 구간을 헛되이 받지 않는다)
  return override or last_saved or first_daily

def first_daily_dates(session: Session) -> dict[str, date]:
  query = select(DailyPrice.stck_shrn_iscd, func.min(DailyPrice.stck_bsop_date)).group_by(DailyPrice.stck_shrn_iscd)
  return dict(session.execute(query).all())

def last_saved_dates(session: Session) -> dict[str, date]:
  query = select(InvestorDailyTrade.stck_shrn_iscd, func.max(InvestorDailyTrade.stck_bsop_date)).group_by(InvestorDailyTrade.stck_shrn_iscd)
  return dict(session.execute(query).all())

def collect(code: str, start: date, end: date, fetch=fetch_page) -> int:
  rows = fetch_range(code, start, end, fetch=fetch)
  with Session(engine) as session, session.begin():
    return upsert_rows(session, rows) if rows else 0

def parse_args(args: list[str]) -> tuple[date | None, list[str]]:
  # 8자리 숫자는 시작일, 6자리는 종목코드
  dates = [datetime.strptime(a, '%Y%m%d').date() for a in args if len(a) == 8 and a.isdigit()]
  return (dates[0] if dates else None), [a for a in args if len(a) == 6]

if __name__ == '__main__':
  override, only = parse_args(sys.argv[1:])
  cutoff = last_closed_date(now_kst())
  with Session(engine) as session:
    firsts, saved = first_daily_dates(session), last_saved_dates(session)
  codes = only or sorted(firsts)
  fetch = with_throttle_and_retry(fetch_page)
  failed = run(codes, lambda code: collect(code, start_of(saved.get(code), firsts[code], override), cutoff, fetch=fetch))
  print(f'끝. 확정 상한 {cutoff} · 실패 {len(failed)}개: {failed}')
  sys.exit(1 if failed else 0)
