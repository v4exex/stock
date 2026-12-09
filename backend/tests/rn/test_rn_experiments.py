from datetime import date, timedelta
from decimal import Decimal

from rn.equity import close_series
from rn.experiments import Config, evaluate, evaluation_line, split_by_date, yearly_line, yearly_returns
from rn.fill import Entry
from rn.portfolio import Accepted, Candidate, PortfolioResult, run_portfolio
from rn.position import Buy, Exit, Trade
from collections import Counter
from fractions import Fraction

START = date(2024, 1, 1)
CAP = 9_000_000

def day(i: int) -> date:
  return START + timedelta(days=i)

def bar(i: int, o: int, h: int, l: int, c: int) -> dict:
  return {'stck_bsop_date': day(i), 'stck_oprc': o, 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c, 'acml_tr_pbmn': 0, 'prdy_vrss': 0}

def winners(n: int, start: int = 0) -> list[Candidate]:
  # 같은 날 n개, 체결 다음 날 +25%로 모두 익절 종료. 종목마다 가격이 달라도 수익률은 같다
  out = []
  for i in range(n):
    rows = [bar(start, 10_000, 10_000, 9_900, 10_000), bar(start + 1, 10_000, 12_500, 9_900, 12_000)]
    out.append(Candidate(f'S{i}', Entry(day(start), 8_000, 15_000, 10_000, 10_000), rows[0], rows))
  return out

def test_evaluate_collects_distribution_over_seeds():
  cands = winners(5)
  series = {c.code: close_series(c.rows) for c in cands}
  days = sorted({d for s in series.values() for d in s.dates})
  e = evaluate(cands, series, days, Config(max_positions=3, capital=CAP), range(5))
  assert e.runs == 5 and e.trades == 3                 # 한도 3개
  assert e.ret[0] == e.ret[1] == e.ret[2] and e.ret[1] > 0   # 종목이 같아 시드와 무관
  assert e.mdd[0] == 0.0                                # 오르기만 해서 낙폭 없음
  assert set(e.yearly) == {2024}

def test_more_positions_take_more_trades():
  cands = winners(8)
  series = {c.code: close_series(c.rows) for c in cands}
  days = sorted({d for s in series.values() for d in s.dates})
  three = evaluate(cands, series, days, Config(max_positions=3, capital=CAP), range(3))
  seven = evaluate(cands, series, days, Config(max_positions=7, capital=CAP), range(3))
  assert three.trades == 3 and seven.trades == 7
  assert seven.ret[1] > 0 and three.ret[1] > 0   # 종목 수가 달라도 총 투입액은 같다

def test_yearly_returns_attributes_pnl_to_year_of_exit():
  entry = Entry(date(2023, 12, 1), 8_000, 15_000, 10_000, 10_000)
  def closed(exit_day: date, price: int) -> Accepted:
    t = Trade(entry, (Buy(entry.date, 10_000, 1_000_000),), (Exit(exit_day, price, Fraction(100), '익절'),), True)
    return Accepted('A', (t,), exit_day)
  result = PortfolioResult((closed(date(2023, 12, 20), 11_000), closed(date(2024, 1, 5), 9_000)), Counter())
  by_year = yearly_returns(result, 10_000_000)
  assert set(by_year) == {2023, 2024} and by_year[2023] > 0 > by_year[2024]

def test_split_by_date():
  cands = winners(2, start=0) + winners(1, start=10)
  before, after = split_by_date(cands, day(5))
  assert len(before) == 2 and len(after) == 1

def test_lines_are_readable():
  cands = winners(3)
  series = {c.code: close_series(c.rows) for c in cands}
  days = sorted({d for s in series.values() for d in s.dates})
  e = evaluate(cands, series, days, Config(capital=CAP), range(2))
  assert '수익률' in evaluation_line('기준', e) and '2024' in yearly_line('기준', e)
