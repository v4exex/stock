# DB 없이: 단일 매수 거래의 손절 · 익절 · 신호 · 만기 정리와 체결가를 확인한다
from datetime import date, timedelta
from fractions import Fraction

from backtest.kis_strategies.trade import simulate, stop_price, take_price
from rn.fill import Entry

D0 = date(2024, 1, 1)

def row(i: int, o=100, h=100, l=100, c=100) -> dict:
  return {'stck_bsop_date': D0 + timedelta(days=i), 'stck_oprc': o, 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c}

def run(rows, flags=None, stop=0.05, take=None, hold=60):
  entry = Entry(rows[0]['stck_bsop_date'], 100, 100, 100, 100)
  return simulate(entry, rows, 0, flags or [False] * len(rows), 1_000_000, stop, take, hold)

def only_exit(trade):
  assert trade.closed and len(trade.exits) == 1
  return trade.exits[0]

def test_prices_use_ticks():
  assert stop_price(10_000, 0.05) == 9_500
  assert take_price(10_000, 0.10) == 11_000
  assert take_price(10_000, None) is None

def test_stop_loss_fills_at_stop_price():
  e = only_exit(run([row(0), row(1, l=90)]))
  assert (e.date, e.price, e.reason) == (D0 + timedelta(days=1), 95, '손절')
  assert e.qty == Fraction(1_000_000, 100)

def test_stop_loss_on_gap_down_fills_at_open():
  e = only_exit(run([row(0), row(1, o=80, h=85, l=78, c=82)]))
  assert (e.price, e.reason) == (80, '손절')

def test_take_profit_fills_at_target_or_gap_up_open():
  assert only_exit(run([row(0), row(1, h=111)], take=0.10)).price == 110
  assert only_exit(run([row(0), row(1, o=120, h=125, l=119, c=121)], take=0.10)).price == 120

def test_same_day_stop_and_take_stop_wins():
  e = only_exit(run([row(0), row(1, h=115, l=90)], take=0.10))
  assert e.reason == '손절'

def test_buy_day_low_counts_for_stop():
  e = only_exit(run([row(0, l=90), row(1)]))
  assert (e.date, e.reason) == (D0, '손절')

def test_exit_signal_sells_next_day_open():
  rows = [row(0), row(1), row(2, o=103, h=105, l=101, c=104), row(3)]
  e = only_exit(run(rows, flags=[False, True, False, False]))
  assert (e.date, e.price, e.reason) == (D0 + timedelta(days=2), 103, '신호')

def test_signal_on_buy_day_sells_next_day():
  e = only_exit(run([row(0), row(1, o=101, h=102, l=99, c=100)], flags=[True, False]))
  assert (e.date, e.price, e.reason) == (D0 + timedelta(days=1), 101, '신호')

def test_expiry_sells_at_open_of_first_day_after_hold_days():
  rows = [row(i) for i in range(0, 5)] + [row(60, o=102, h=103, l=101, c=102), row(61, o=104, h=104, l=104, c=104)]
  e = only_exit(run(rows, hold=60))
  assert (e.date, e.price, e.reason) == (D0 + timedelta(days=61), 104, '만기')

def test_open_when_data_ends():
  trade = run([row(0), row(1)])
  assert not trade.closed and trade.exits == ()
