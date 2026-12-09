from datetime import date, timedelta

from backtest.capital.sim import Plan, cost_before, cost_timeline, evaluate, simulate, trade_book, unit_of
from backtest.capital.credit import Credit, shortfall
from backtest.capital.curve import build_curve, holding_of, totals_of
from rn.equity import close_series
from rn.fill import Entry
from rn.portfolio import Candidate
from rn.position import simulate_position

START = date(2024, 1, 1)
OWN = 1_500_000
PLAN = Plan(OWN, unit_of(OWN, 2), 2, 1.0, hold_days=60, breakeven=None)   # 1차 20만 원 · 2차 40만 원

def day(i: int) -> date:
  return START + timedelta(days=i)

def bar(i: int, o: int, h: int, l: int, c: int) -> dict:
  return {'stck_bsop_date': day(i), 'stck_oprc': o, 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c, 'acml_tr_pbmn': 0, 'prdy_vrss': 0}

def cand(code: str, start: int, rows_after: list[dict], price: int = 10_000) -> Candidate:
  rows = [bar(start, price, price, price - 100, price)] + rows_after
  return Candidate(code, Entry(day(start), price - 2_000, price + 5_000, price, price), rows[0], rows)

def winner(start: int) -> Candidate:
  return cand('W', start, [bar(start + 1, 10_000, 12_500, 9_900, 12_000)])   # 다음 날 +20% 넘겨 전량 익절

def days_list(n: int = 10) -> list[date]:
  return [day(i) for i in range(n)]

def test_unit_of_is_fraction_of_fifteen():
  assert unit_of(30_000_000, 2) == 4_000_000 and unit_of(30_000_000, 1) == 2_000_000

def test_cost_timeline_tracks_cost_after_each_event():
  trade = simulate_position(winner(0).entry, winner(0).rows, 60, PLAN.steps, None, False, 200_000)
  dates, costs = cost_timeline(trade)
  assert costs[0] == 200_000 and costs[-1] < 1e-6
  assert cost_before((dates, costs), day(0)) == 0.0 and cost_before((dates, costs), day(1)) == 200_000

def test_cap_skips_new_signal_when_cost_would_exceed_limit():
  plan = PLAN._replace(cap=0.2)   # 한도 30만 원: 1차 20만 원 하나만 들어간다
  held = lambda code: cand(code, 0, [bar(1, 10_000, 10_100, 9_900, 10_000)])   # 청산 없이 보유
  run = simulate(plan, [held('A'), held('B')], days_list(), trade_book(plan))
  assert len(run.slots) == 1 and run.skipped_cap == 1

def test_second_buy_is_dropped_when_cap_is_exceeded():
  plan = PLAN._replace(cap=0.2)
  dip = cand('A', 0, [bar(1, 10_000, 10_000, 7_900, 8_000)])   # 2차 가격(8,000)에 닿는다
  run = simulate(plan, [dip], days_list(), trade_book(plan))
  assert run.skipped_second == 1 and len(run.slots[0].info.trade.buys) == 1

def test_evaluate_reports_gain_of_winner():
  plan = PLAN._replace(cap=None)
  c = winner(0)
  series = {'W': close_series(c.rows)}
  r = evaluate(plan, [c], days_list(3), 1.0, series, trade_book(plan), costs=(0.0, 0.0))
  assert r.trades == 1 and r.annual_return > 0 and r.drawdown.depth == 0.0

def test_totals_keep_realized_pnl_after_exit():
  c = winner(0)
  trade = simulate_position(c.entry, c.rows, 60, PLAN.steps, None, False, 200_000)
  curve = build_curve(holding_of('W', c.rows, close_series(c.rows), trade), days_list(4), 0.0, 0.0)
  pnl, mv = totals_of([curve], 4)
  assert pnl[0] == 0 and pnl[3] == pnl[1] > 0 and mv[3] == 0

def test_shortfall_is_zero_without_loan_and_positive_when_thin():
  credit = Credit()
  assert shortfall(1_000, 0, 900, credit) == 0.0               # 융자 없음
  assert shortfall(1_000, -500, 1_600, credit) == 0.0          # 융자 1,100 · 담보비율 145%: 기준(140%) 이상
  assert shortfall(1_000, -500, 2_000, credit) == 500.0        # 융자 1,500 · 담보비율 133% → 150%로 복구하려면 500 매도
