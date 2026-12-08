from datetime import date, timedelta

from rn_fill import Entry
from rn_portfolio import Candidate, run_portfolio, summarize, unit_for

START = date(2024, 1, 1)
CAPITAL = 9_000_000   # 1차 금액 100만 원 (3종목)

def day(offset: int) -> date:
  return START + timedelta(days=offset)

def bar(offset: int, o: int, h: int, l: int, c: int, value: int = 0, prdy: int = 0) -> dict:
  return {'stck_bsop_date': day(offset), 'stck_oprc': o, 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c,
          'acml_tr_pbmn': value, 'prdy_vrss': prdy}

def winner_rows(start: int, price: int = 10_000) -> list[dict]:
  # 체결 다음 날 +20%를 넘겨 3목표 모두 익절로 끝난다
  return [bar(start + 1, price, int(price * 1.25), price - 100, int(price * 1.2))]

def cand(code: str, start: int, price: int = 10_000, value: int = 0, extra=None) -> Candidate:
  entry = Entry(day(start), price - 2_000, price + 5_000, price, price)
  rows = [bar(start, price, price, price - 100, price, value=value)] + (extra if extra is not None else winner_rows(start, price))
  return Candidate(code, entry, rows[0], rows)

def test_unit_for_splits_capital_by_three_per_slot():
  assert unit_for(9_000_000, 3) == 1_000_000
  assert unit_for(9_000_000, 5) == 600_000

def test_takes_highest_value_first_when_over_limit():
  cands = [cand(c, 0, value=v) for c, v in (('A', 10), ('B', 40), ('C', 30), ('D', 20))]
  result = run_portfolio(cands, CAPITAL, max_positions=3, priority='value')
  assert [a.code for a in result.accepted] == ['B', 'C', 'D']
  assert result.rejected == {'한도': 1}

def test_takes_largest_drop_first():
  cands = [Candidate('A', Entry(day(0), 8_000, 15_000, 10_000, 10_000), bar(0, 10_000, 10_000, 9_900, 9_000, prdy=-500), winner_rows(0)),
           Candidate('B', Entry(day(0), 8_000, 15_000, 10_000, 10_000), bar(0, 10_000, 10_000, 9_900, 8_000, prdy=-2_000), winner_rows(0))]
  result = run_portfolio(cands, CAPITAL, max_positions=1, priority='drop')
  assert [a.code for a in result.accepted] == ['B']

def test_same_stock_not_bought_while_held():
  first = cand('A', 0, extra=[bar(1, 10_000, 10_100, 9_900, 10_000)])   # 청산되지 않고 계속 보유
  second = cand('A', 5)
  result = run_portfolio([first, second], CAPITAL)
  assert len(result.accepted) == 1 and result.rejected == {'보유 중': 1}

def test_slot_is_free_after_position_ends():
  cands = [cand('A', 0), cand('B', 10)]   # A는 1일째에 모두 익절로 끝난다
  result = run_portfolio(cands, CAPITAL, max_positions=1)
  assert [a.code for a in result.accepted] == ['A', 'B']

def test_slot_is_busy_on_exit_day():
  cands = [cand('A', 0), cand('B', 1)]   # A의 마지막 익절이 1일째
  result = run_portfolio(cands, CAPITAL, max_positions=1)
  assert [a.code for a in result.accepted] == ['A'] and result.rejected == {'한도': 1}

def test_open_position_blocks_slot_forever():
  held = cand('A', 0, extra=[bar(1, 10_000, 10_100, 9_900, 10_000)])
  result = run_portfolio([held, cand('B', 300)], CAPITAL, max_positions=1)
  assert [a.code for a in result.accepted] == ['A'] and result.accepted[0].end is None

def test_skips_stock_when_first_buy_is_less_than_one_share():
  result = run_portfolio([cand('A', 0, price=1_200_000)], CAPITAL)   # 1차 금액 100만 원 < 1주
  assert result.accepted == () and result.rejected == {'1주 미만': 1}

def test_summary_counts_closed_open_and_pnl():
  held = cand('H', 0, extra=[bar(1, 10_000, 10_100, 9_900, 10_000)])
  result = run_portfolio([cand('A', 0, value=2), held], CAPITAL, max_positions=3, priority='value')
  s = summarize(result, CAPITAL)
  assert (s.count, s.closed, s.open, s.wins) == (2, 1, 1, 1)
  assert round(s.pnl) == round(1_000_000 * 0.135) and round(s.return_on_capital, 5) == round(135_000 / CAPITAL, 5)
