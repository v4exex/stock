from datetime import date, timedelta
from fractions import Fraction

from rn_fill import Entry
from rn_portfolio import Accepted
from rn_position import Buy, Exit, Trade
from rn_stats import MIN_SAMPLE, stats_lines, trade_stats

START = date(2024, 1, 1)

def day(i: int) -> date:
  return START + timedelta(days=i)

def trade(exits: list[tuple[int, int, str]], buys=None, closed=True) -> Trade:
  # 10,000원 1주(투입 10,000원). exits: (날짜 offset, 가격, 사유), 수량은 1을 균등 분배
  entry = Entry(day(0), 8_000, 15_000, 10_000, 10_000)
  qty = Fraction(1, len(exits)) if exits else Fraction(0)
  return Trade(entry, tuple(buys or [Buy(day(0), 10_000, 10_000)]), tuple(Exit(day(d), p, qty, r) for d, p, r in exits), closed)

def acc(*trades: Trade) -> Accepted:
  closed = all(t.closed for t in trades)
  end = max(e.date for t in trades for e in t.exits) if closed else None
  return Accepted('A', tuple(trades), end)

TRIPLE = [(1, 10_700, '익절'), (2, 11_350, '익절'), (3, 12_000, '익절')]   # 평균 +13.5%

def test_win_rate_mean_payoff_and_hold_days():
  accepted = (acc(trade(TRIPLE)), acc(trade([(90, 9_000, '만기')])), acc(trade([(1, 10_700, '익절'), (60, 10_500, '만기')])))
  s = trade_stats(accepted, 0, 0)
  assert s.closed == 3 and s.open == 0
  assert round(s.win_rate, 4) == round(2 / 3, 4)
  returns = [0.135, -0.10, (10_700 + 10_500) / 2 / 10_000 - 1]
  assert round(s.mean_return, 6) == round(sum(returns) / 3, 6) and round(s.median_return, 6) == round(0.06, 6)
  assert round(s.payoff, 4) == round(((0.135 + 0.06) / 2) / 0.10, 4)
  assert round(s.avg_hold_days, 4) == round((3 + 90 + 60) / 3, 4)

def test_reach_rates_count_profit_exits():
  accepted = (acc(trade(TRIPLE)), acc(trade([(90, 9_000, '만기')])), acc(trade([(1, 10_700, '익절'), (60, 10_500, '만기')])))
  assert trade_stats(accepted, 0, 0).reach == (2 / 3, 1 / 3, 1 / 3)

def test_open_trades_are_counted_but_not_scored():
  accepted = (acc(trade(TRIPLE)), acc(trade([], closed=False)))
  s = trade_stats(accepted, 0, 0)
  assert (s.closed, s.open) == (1, 1) and s.win_rate == 1.0

def test_second_and_rebuy_rates():
  with_second = trade([(90, 9_000, '만기')], buys=[Buy(day(0), 10_000, 10_000), Buy(day(5), 8_000, 20_000)])
  accepted = (acc(trade(TRIPLE)), acc(with_second), acc(trade([(3, 9_800, '본절')]), trade([(80, 9_000, '만기')])))
  s = trade_stats(accepted, 0, 0)
  assert round(s.second_rate, 4) == round(1 / 3, 4) and round(s.rebuy_rate, 4) == round(1 / 3, 4)

def test_no_closed_trades():
  s = trade_stats((acc(trade([], closed=False)),), 0, 0)
  assert s.closed == 0 and s.open == 1 and s.win_rate is None and s.small
  assert '청산된 거래 없음' in stats_lines('x', s)[0]

def test_small_sample_flag_and_note():
  few = trade_stats(tuple(acc(trade(TRIPLE)) for _ in range(MIN_SAMPLE - 1)), 0, 0)
  enough = trade_stats(tuple(acc(trade(TRIPLE)) for _ in range(MIN_SAMPLE)), 0, 0)
  assert few.small and not enough.small
  assert '표본 부족' in stats_lines('가', few)[0] and '표본 부족' not in stats_lines('가', enough)[0]

def test_costs_lower_returns():
  accepted = (acc(trade(TRIPLE)),)
  assert trade_stats(accepted).mean_return < trade_stats(accepted, 0, 0).mean_return
