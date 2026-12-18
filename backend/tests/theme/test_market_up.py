# 지수가 크게 오른 날 표시
from datetime import date
from decimal import Decimal

from theme.market import index_changes, market_note, market_up_days

def idx(day: int, close: str) -> dict:
  return {'stck_bsop_date': date(2026, 3, day), 'bstp_nmix_prpr': Decimal(close)}

KOSPI = [idx(3, '1000'), idx(4, '1030'), idx(5, '1040')]
KOSDAQ = [idx(3, '500'), idx(4, '500'), idx(5, '525')]

def test_index_changes_from_prev_close():
  assert index_changes(KOSPI) == {date(2026, 3, 4): 0.03, date(2026, 3, 5): float(Decimal(10) / Decimal(1030))}

def test_market_up_days_keeps_only_risen_indexes():
  days = market_up_days({'코스피': KOSPI, '코스닥': KOSDAQ})
  assert days == {date(2026, 3, 4): {'코스피': 0.03}, date(2026, 3, 5): {'코스닥': 0.05}}

def test_market_note():
  days = market_up_days({'코스피': KOSPI})
  assert market_note(date(2026, 3, 4), days) == '[지수 급등 코스피 +3.0%]'
  assert market_note(date(2026, 3, 5), days) == ''
