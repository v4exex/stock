from datetime import date, timedelta
from fractions import Fraction

from rn_equity import Series, close_on, close_series, equity_curve, max_drawdown, pnl_by_day
from rn_fill import Entry
from rn_position import Buy, Exit, Trade

START = date(2024, 1, 1)

def day(i: int) -> date:
  return START + timedelta(days=i)

DAYS = [day(i) for i in range(5)]
ENTRY = Entry(day(0), 8_000, 15_000, 10_000, 10_000)

def one_share_trade(exit_day: int, exit_price: int) -> Trade:
  # 10,000원 1주를 day0에 사서 exit_day에 전량 판다
  return Trade(ENTRY, (Buy(day(0), 10_000, 10_000),), (Exit(day(exit_day), exit_price, Fraction(1), '익절'),), True)

SERIES = Series(DAYS, [10_000, 9_000, 11_000, 12_000, 12_500])

def test_close_series_and_close_on():
  rows = [{'stck_bsop_date': day(0), 'stck_clpr': 100}, {'stck_bsop_date': day(2), 'stck_clpr': 120}]
  s = close_series(rows)
  assert close_on(s, day(1)) == 100 and close_on(s, day(2)) == 120 and close_on(s, day(-1)) is None

def test_pnl_marks_to_market_then_locks_realized():
  pnl = pnl_by_day((one_share_trade(3, 12_000),), SERIES, DAYS)
  assert pnl == [0.0, -1_000.0, 1_000.0, 2_000.0, 2_000.0]   # 청산 뒤에는 확정 손익이 유지된다

def test_pnl_is_zero_before_first_buy():
  late = Trade(Entry(day(2), 8_000, 15_000, 10_000, 10_000), (Buy(day(2), 10_000, 10_000),), (), False)
  assert pnl_by_day((late,), SERIES, DAYS)[:2] == [0.0, 0.0]

def test_open_position_follows_close():
  open_trade = Trade(ENTRY, (Buy(day(0), 10_000, 10_000),), (), False)
  assert pnl_by_day((open_trade,), SERIES, DAYS) == [0.0, -1_000.0, 1_000.0, 2_000.0, 2_500.0]

def test_costs_reduce_cash_flows():
  pnl = pnl_by_day((one_share_trade(3, 12_000),), SERIES, DAYS, buy_cost=0.001, sell_cost=0.002)
  assert round(pnl[0], 6) == -10.0   # 매수 수수료 10원
  assert round(pnl[3], 6) == round(12_000 * 0.998 - 10_000 * 1.001, 6)

def test_equity_curve_sums_positions_on_top_of_capital():
  curve = equity_curve([((one_share_trade(3, 12_000),), SERIES), ((one_share_trade(1, 9_000),), SERIES)], DAYS, 100_000)
  assert curve == [100_000.0, 99_000.0 - 1_000.0 + 0.0, 100_000 + 1_000 - 1_000, 100_000 + 2_000 - 1_000, 100_000 + 2_000 - 1_000]

def test_max_drawdown_finds_deepest_peak_to_trough():
  days = [day(i) for i in range(6)]
  dd = max_drawdown(days, [100, 120, 90, 110, 80, 130])
  assert round(dd.depth, 4) == round(80 / 120 - 1, 4) and dd.peak_date == day(1) and dd.trough_date == day(4)

def test_max_drawdown_zero_when_always_rising():
  dd = max_drawdown([day(0), day(1)], [100, 110])
  assert dd.depth == 0.0 and dd.trough_date is None
