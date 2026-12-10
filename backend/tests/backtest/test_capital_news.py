# DB 없이: 후보 제외와 보유 중 악재 날짜 판정만 확인한다
from datetime import date

from backtest.capital.news import bad_day_of, split_by_bad_news
from rn.fill import Entry
from rn.portfolio import Candidate

def cand(code: str, day: date) -> Candidate:
  return Candidate(code, Entry(day, 100, 200, 150, 150), {}, [])

DATES = {'A': [date(2024, 3, 1)]}

def test_excludes_when_bad_news_in_window_before_entry():
  kept, dropped = split_by_bad_news([cand('A', date(2024, 3, 5)), cand('A', date(2024, 3, 20)), cand('B', date(2024, 3, 5))], DATES, 10)
  assert [(c.code, c.entry.date) for c in dropped] == [('A', date(2024, 3, 5))]
  assert len(kept) == 2

def test_entry_day_disclosure_is_not_excluded_but_triggers_exit():
  c = cand('A', date(2024, 3, 1))
  assert split_by_bad_news([c], DATES, 10) == ([c], [])
  assert bad_day_of(DATES, 60)(c) == date(2024, 3, 1)

def test_bad_day_only_inside_holding_period():
  day_of = bad_day_of(DATES, 60)
  assert day_of(cand('A', date(2024, 2, 1))) == date(2024, 3, 1)
  assert day_of(cand('A', date(2023, 11, 1))) is None   # 만기(60일) 뒤
  assert day_of(cand('A', date(2024, 3, 5))) is None    # 이미 지난 공시
