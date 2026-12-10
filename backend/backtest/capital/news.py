# 악재 공시를 자본 배분 백테스트에 붙이는 순수 함수 (rn기법.md 15-2절 이후). DB는 load_titles만 읽는다
# 제외: 체결 전날까지 직전 window일 안에 악재 공시가 있으면 그 신호를 건너뛴다 (체결일 당일 공시는 지정가를 걸어 둔 뒤라 못 피한다)
# 정리: 체결일 당일을 포함해 보유 중 처음 나온 악재 공시의 다음 거래일 시가에 전량 판다
from datetime import date, timedelta
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Disclosure
from rn.portfolio import Candidate
from screening.bad_news import first_between, recent_before

START = date(2020, 1, 15)   # 공시가 2020-01-02부터라 앞쪽 직전 window일을 볼 수 있는 시점부터

def load_titles(session: Session) -> list[tuple[str, date, str]]:
  query = select(Disclosure.iscd1, Disclosure.data_dt, Disclosure.hts_pbnt_titl_cntt)
  return [(code, day, title) for code, day, title in session.execute(query)]

def is_excluded(cand: Candidate, dates: dict[str, list[date]], window: int) -> bool:
  return recent_before(dates.get(cand.code, []), cand.entry.date - timedelta(days=1), window)

def split_by_bad_news(candidates: list[Candidate], dates: dict[str, list[date]], window: int) -> tuple[list[Candidate], list[Candidate]]:
  # (남긴 신호, 제외한 신호)
  kept = [c for c in candidates if not is_excluded(c, dates, window)]
  dropped = [c for c in candidates if is_excluded(c, dates, window)]
  return kept, dropped

def bad_day_of(dates: dict[str, list[date]], hold_days: int) -> Callable[[Candidate], date | None]:
  # 후보마다 보유 기간(체결일 ~ 만기) 중 처음 나온 악재 공시 날짜. trade_book에 넘긴다
  def day_of(cand: Candidate) -> date | None:
    entry = cand.entry.date
    return first_between(dates.get(cand.code, []), entry - timedelta(days=1), entry + timedelta(days=hold_days))
  return day_of
