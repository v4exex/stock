# DB에 이미 있는 종목의 과거 일봉을 더 받는다. 끊겨도 다시 돌리면 이어진다
# 사용: uv run python -m collect.collect/backfill_history 20100101 20141231
import sys
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from collect.daily import collect
from collect.universe import run, with_throttle_and_retry
from database import engine
from models import DailyPrice

def parse_day(text: str) -> date:
  return datetime.strptime(text, '%Y%m%d').date()

def codes_in_db() -> list[str]:
  with Session(engine) as session:
    return sorted(session.scalars(select(DailyPrice.stck_shrn_iscd).distinct()))

def codes_with_history(end: date) -> set[str]:
  # 이미 end 이하 일봉이 있는 종목 = 받은 종목
  with Session(engine) as session:
    stmt = (select(DailyPrice.stck_shrn_iscd)
            .group_by(DailyPrice.stck_shrn_iscd)
            .having(func.min(DailyPrice.stck_bsop_date) <= end))
    return set(session.scalars(stmt))

def codes_to_fetch(all_codes: list[str], done: set[str]) -> list[str]:
  return [c for c in all_codes if c not in done]

if __name__ == '__main__':
  start, end = parse_day(sys.argv[1]), parse_day(sys.argv[2])
  codes = codes_to_fetch(codes_in_db(), codes_with_history(end))
  print(f'받을 종목 {len(codes)}개 ({start} ~ {end})', flush=True)
  fetch = with_throttle_and_retry()
  failed = run(codes, lambda c: collect(c, start, end, fetch=fetch))
  print(f'끝. 실패 {len(failed)}개: {failed}')
