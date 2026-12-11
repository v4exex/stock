from datetime import date

from backtest.investor_split import CONDITIONS, flow_before, split_by_flow
from rn.fill import Entry
from rn.portfolio import Candidate

FLOW = ([date(2024, 1, 2), date(2024, 1, 3), date(2024, 1, 4)], [10, -20, 5], [0, -10, 0])

def cand(code: str, d: date) -> Candidate:
  return Candidate(code, Entry(d, 1000, 1500, 1040, 1040), {}, [])

def test_flow_before_excludes_the_entry_day():
  assert flow_before(FLOW, date(2024, 1, 4), 1) == (-20, -10)

def test_flow_before_sums_window():
  assert flow_before(FLOW, date(2024, 1, 5), 2) == (-15, -10)

def test_flow_before_none_without_history():
  assert flow_before(FLOW, date(2024, 1, 2), 1) is None
  assert flow_before(None, date(2024, 1, 2), 1) is None

def test_split_by_flow_separates_sign_and_skips_unknown():
  pos, neg = split_by_flow([cand('A', date(2024, 1, 3)), cand('A', date(2024, 1, 4)), cand('B', date(2024, 1, 4))], {'A': FLOW}, 1, CONDITIONS['합계>0'])
  assert [c.entry.date for c in pos] == [date(2024, 1, 3)]
  assert [c.entry.date for c in neg] == [date(2024, 1, 4)]

def test_both_buy_needs_foreign_and_institution_positive():
  both = CONDITIONS['양매수']
  assert both(1, 1) and not both(5, 0) and not both(-1, 9)

def test_both_first_puts_both_buy_before_bigger_drop():
  from backtest.investor_split import both_first
  rows = lambda prdy: {'stck_clpr': 1000, 'prdy_vrss': prdy}
  a = Candidate('A', Entry(date(2024, 1, 3), 1000, 1500, 1040, 1040), rows(-10), [])   # 덜 떨어짐, 양매수
  b = Candidate('B', Entry(date(2024, 1, 3), 1000, 1500, 1040, 1040), rows(-90), [])   # 더 떨어짐
  key = both_first({('A', date(2024, 1, 3))})
  assert sorted([b, a], key=key) == [a, b]
