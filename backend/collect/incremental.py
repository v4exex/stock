# 이미 받은 종목의 일봉을 이어서 받는다 (장 마감 후에 실행). 사용: uv run python -m collect.incremental
# 마지막 저장일 당일부터 다시 받아 덮어쓴다 (그날 값이 장중에 저장됐어도 확정 값으로 바뀐다). 마감 전에는 오늘 일봉을 받지 않는다
# 새로 생긴 종목은 collect/universe.py가 처음부터 받는다
from datetime import date
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from collect.daily import collect
from collect.universe import run, with_throttle_and_retry
from database import engine
from kis.market_hours import last_closed_date, now_kst
from models import DailyPrice

def last_dates() -> dict[str, date]:
  with Session(engine) as session:
    query = select(DailyPrice.stck_shrn_iscd, func.max(DailyPrice.stck_bsop_date)).group_by(DailyPrice.stck_shrn_iscd)
    return dict(session.execute(query).all())

def plan(last_by_code: dict[str, date], cutoff: date) -> dict[str, date]:
  # 종목 → 받기 시작할 날짜(마지막 저장일). 마지막 저장일이 확정 상한보다 뒤(장중 봉)면 아직 받을 게 없다
  return {code: last for code, last in last_by_code.items() if last <= cutoff}

def run_incremental(starts: dict[str, date], cutoff: date, collect_one: Callable[[str, date, date], int]) -> list[str]:
  return run(list(starts), lambda code: collect_one(code, starts[code], cutoff))

if __name__ == '__main__':
  cutoff = last_closed_date(now_kst())
  starts = plan(last_dates(), cutoff)
  print(f'확정 상한 {cutoff} · 받을 종목 {len(starts)}개')
  fetch = with_throttle_and_retry()
  failed = run_incremental(starts, cutoff, lambda code, start, end: collect(code, start, end, fetch=fetch))
  print(f'끝. 실패 {len(failed)}개: {failed}')
