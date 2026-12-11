# 스크리너 실행 묶음: DB 읽기 → 유니버스 → 후보. CLI(screening/cli.py)와 텔레그램 봇이 같이 쓴다 (DB는 읽기만, 장중 봉은 저장하지 않는다)
from datetime import date, timedelta
from typing import NamedTuple

from sqlalchemy.orm import Session

from backtest.check_splits import load_rows
from collect.universe import with_throttle_and_retry
from database import engine
from kis.universe import load_candidates
from screening.live_screen import fetch_live_bars, screen_now
from kis.market_hours import confirmed_rows, last_closed_date, now_kst
from screening.bad_news_alert import with_bad_news
from screening.investor_flow import with_investor_flow
from screening.screener import screen_all
from screening.universe_filter import select_universe

class Screened(NamedTuple):
  as_of: date
  universe: list[dict]
  found: list[dict]
  fetched: int = 0   # 장중 조회에서 오늘 봉을 받은 종목 수
  failed: int = 0    # 장중 조회에서 받기 실패한 종목 수
  excluded: int = 0  # 수급 필터로 뺀 후보 수

def latest_date(rows_by_code: dict) -> date:
  return max(rows[-1]['stck_bsop_date'] for rows in rows_by_code.values() if rows)

def load_confirmed() -> tuple[dict, date]:
  # 장 마감 전에는 오늘 반쪽 봉을 쓰지 않는다
  with Session(engine) as session:
    loaded = load_rows(session)
  cutoff = last_closed_date(now_kst())
  rows_by_code = {code: confirmed_rows(rows, cutoff) for code, rows in loaded.items()}
  return rows_by_code, latest_date(rows_by_code)

def screen_confirmed() -> Screened:
  # 확정 일봉 기준 "내일 후보"
  rows_by_code, as_of = load_confirmed()
  universe = select_universe(load_candidates(), rows_by_code, as_of)
  # 체결일은 다음 거래일이라 기준일 당일 수급까지 본다
  found, excluded = with_investor_flow(screen_all(universe, rows_by_code, as_of), as_of + timedelta(days=1))
  return Screened(as_of, universe, with_bad_news(found, as_of), excluded=excluded)

def screen_live() -> Screened | None:
  # 장중 현재가 기준 후보. 오늘 장중 데이터가 없으면(휴장 · 장 시작 전) None
  rows_by_code, as_of = load_confirmed()
  universe = select_universe(load_candidates(), rows_by_code, as_of)
  today = now_kst().date()
  bars, failed = fetch_live_bars([s['code'] for s in universe], today, fetch=with_throttle_and_retry())
  if not bars:
    return None
  found, excluded = with_investor_flow(screen_now(universe, rows_by_code, bars, today), today)
  return Screened(today, universe, with_bad_news(found, today), len(bars), len(failed), excluded)
