from datetime import date

from kis.order_guard import check_order, order_limit

TODAY = date(2026, 12, 11)
KEY = ('005930', date(2026, 12, 10), 'first')
OK = dict(mode='live', capital=1_000_000, amount=111_000, key=KEY, today=TODAY, placed=set())

def blocked(**over) -> str | None:
  return check_order(**{**OK, **over})

def test_limit_is_second_buy_amount():
  assert order_limit(1_000_000) == 222_222

def test_passes_when_everything_is_fine():
  assert blocked() is None

def test_off_mode_blocks_even_with_good_values():
  assert 'TRADING_MODE' in blocked(mode='off')

def test_missing_capital_or_nonpositive_amount_blocks():
  assert 'TOTAL_CAPITAL' in blocked(capital=None)
  assert blocked(amount=0) and blocked(amount=-5)

def test_amount_over_limit_blocks_but_limit_itself_passes():
  assert '상한' in blocked(amount=222_223)
  assert blocked(amount=222_222) is None

def test_stale_or_future_alert_blocks_weekend_gap_passes():
  assert '너무 달라' in blocked(key=('005930', date(2026, 12, 4), 'first'))
  assert '너무 달라' in blocked(key=('005930', date(2026, 12, 12), 'first'))
  assert blocked(key=('005930', date(2026, 12, 7), 'first'), today=date(2026, 12, 11)) is None   # 4일 전은 허용

def test_duplicate_blocks_but_second_order_and_other_code_are_separate():
  assert '이미 1차' in blocked(placed={KEY})
  assert blocked(placed={KEY}, key=('005930', date(2026, 12, 10), 'second')) is None
  assert blocked(placed={KEY}, key=('000660', date(2026, 12, 10), 'first')) is None
