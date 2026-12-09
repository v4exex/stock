# 유니버스 최종 필터: 대형주 면제 · 중소형 거래대금 조건 · 가격 · 기간 경계
from datetime import date, timedelta

from screening.universe_filter import big_volume_days, last_close, select_universe, tier

AS_OF = date(2026, 12, 8)
BIG = 150_000_000_000

def bar(days_ago: int, close=5000, value=1_000_000_000) -> dict:
  return {'stck_bsop_date': AS_OF - timedelta(days=days_ago), 'stck_clpr': close, 'acml_tr_pbmn': value}

def stock(code='000010', cap=5000) -> dict:
  return {'code': code, 'name': '', 'market_cap': cap}

def test_big_volume_days_counts_threshold_inclusive():
  rows = [bar(1, value=BIG), bar(2, value=BIG - 1), bar(3, value=BIG * 2)]
  assert big_volume_days(rows, AS_OF) == 2

def test_big_volume_days_window_is_365_calendar_days():
  assert big_volume_days([bar(364, value=BIG)], AS_OF) == 1
  assert big_volume_days([bar(365, value=BIG)], AS_OF) == 0  # 365일 전은 범위 밖

def test_mid_cap_needs_big_volume_day():
  assert tier(stock(cap=5000), [bar(1)], AS_OF) is None
  assert tier(stock(cap=5000), [bar(1), bar(100, value=BIG)], AS_OF) == 'mid'

def test_large_cap_is_exempt_from_volume():
  assert tier(stock(cap=100000), [bar(1)], AS_OF) == 'large'

def test_cap_below_minimum_is_excluded_even_with_volume():
  assert tier(stock(cap=2999), [bar(1, value=BIG)], AS_OF) is None

def test_price_must_exceed_1000():
  assert tier(stock(cap=100000), [bar(1, close=1000)], AS_OF) is None
  assert tier(stock(cap=100000), [bar(1, close=1001)], AS_OF) == 'large'

def test_no_rows_is_excluded():
  assert tier(stock(cap=100000), [], AS_OF) is None

def test_last_close_ignores_future_rows():
  rows = [bar(5, close=111), bar(1, close=222), bar(-3, close=999)]
  assert last_close(rows, AS_OF) == 222

def test_select_universe_attaches_tier_and_sorts_by_cap():
  stocks = [stock('000010', 5000), stock('000020', 120000), stock('000030', 9000), stock('000040', 8000)]
  rows = {
    '000010': [bar(1, value=BIG)],
    '000020': [bar(1)],
    '000030': [bar(1)],  # 중소형인데 거래대금 미달
  }  # 000040은 일봉 없음
  picked = select_universe(stocks, rows, AS_OF)
  assert [(s['code'], s['tier']) for s in picked] == [('000020', 'large'), ('000010', 'mid')]
  assert picked[1]['big_volume_days'] == 1
