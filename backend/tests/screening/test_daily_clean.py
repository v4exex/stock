# 일봉 정제: 삼성전자 2018 액면분할 값(12절)과 거래정지 봉으로 확인한다
from datetime import date

from screening.daily_clean import clean_for_backtest, drop_halted, is_split_day, since_last_split, split_dates

def bar(day: int, close: int, vrss: int | None, vol: int = 1000, month: int = 5) -> dict:
  return {'stck_bsop_date': date(2018, month, day), 'stck_clpr': close, 'prdy_vrss': vrss, 'acml_vol': vol}

# 삼성전자: 2018-04-27 종가 2,650,000 → 분할 → 2018-05-04 종가 53,000 (prdy_vrss 1,100, 기준가 51,900)
SPLIT = [
  bar(27, 2650000, 0, month=4),
  bar(4, 53000, 1100),
  bar(8, 52600, -400),
]

def test_normal_day_is_not_split():
  assert not is_split_day(bar(4, 53000, 0), bar(8, 52600, -400))

def test_samsung_split_day_is_detected():
  assert split_dates(SPLIT) == [date(2018, 5, 4)]

def test_first_row_and_missing_vrss_are_not_judged():
  assert split_dates([bar(4, 53000, None)]) == []
  assert split_dates([bar(4, 53000, 0), bar(8, 99999, None)]) == []

def test_since_last_split_keeps_from_split_day():
  assert [r['stck_bsop_date'] for r in since_last_split(SPLIT)] == [date(2018, 5, 4), date(2018, 5, 8)]

def test_since_last_split_without_split_returns_all():
  rows = [bar(4, 53000, 0), bar(8, 52600, -400)]
  assert since_last_split(rows) == rows

def test_since_last_split_uses_the_last_of_several():
  rows = SPLIT + [bar(9, 26300, 100), bar(10, 26000, -300)]  # 두 번째 분할(전날 52,600 → 기준 26,200)
  assert [r['stck_bsop_date'] for r in since_last_split(rows)] == [date(2018, 5, 9), date(2018, 5, 10)]

def test_drop_halted_removes_zero_volume_bars():
  rows = [bar(4, 53000, 0), bar(8, 53000, 0, vol=0), bar(9, 52600, -400)]
  assert [r['stck_bsop_date'] for r in drop_halted(rows)] == [date(2018, 5, 4), date(2018, 5, 9)]

def test_halted_bar_does_not_cause_false_split():
  rows = [bar(4, 53000, 0), bar(8, 53000, 0, vol=0), bar(9, 52600, -400)]
  assert split_dates(rows) == []

def test_clean_for_backtest_applies_both():
  rows = SPLIT[:2] + [bar(8, 52600, -400, vol=0), bar(9, 52000, -600)]
  cleaned = clean_for_backtest(rows)
  assert [r['stck_bsop_date'] for r in cleaned] == [date(2018, 5, 4), date(2018, 5, 9)]

def test_small_adjustment_like_rights_offering_is_not_split_by_default():
  prev, row = bar(4, 53000, 0), bar(8, 49000, 1000)  # 기준가 48,000 (전날 대비 -9%)
  assert not is_split_day(prev, row)
  assert is_split_day(prev, row, min_change=0)  # 임계값 0이면 권리락도 분할
  assert split_dates([prev, row], min_change=0) == [date(2018, 5, 8)]

def test_threshold_boundary_is_inclusive():
  prev = bar(4, 50000, 0)
  assert is_split_day(prev, bar(8, 40000, 0))       # 기준가 40,000 = 정확히 -20%
  assert not is_split_day(prev, bar(8, 40100, 0))   # 기준가 40,100 = -19.8%
