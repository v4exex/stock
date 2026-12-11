from datetime import date, timedelta

from rn.fill import Entry
from rn.portfolio import Candidate, percentile, random_baseline, rank_pct, run_portfolio, summarize, unit_for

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
  s = summarize(result, CAPITAL)   # 기본은 비용을 뺀 손익
  assert (s.count, s.closed, s.open, s.wins) == (2, 1, 1, 1)
  assert round(s.pnl) == round(1_000_000 * 0.135 - 1_000_000 * 0.0005 - 1_135_000 * 0.0025)

# ── 무작위 기준선 ──

def many_same_day(n: int) -> list[Candidate]:
  # 같은 날 n개, 종목마다 체결 뒤 결과가 다르다 (코드 끝 숫자만큼 오른다)
  out = []
  for i in range(n):
    rows = [bar(0, 10_000, 10_000, 9_900, 10_000), bar(1, 10_000, 10_000 + 400 * (i + 1), 9_900, 10_100)]
    out.append(Candidate(f'S{i}', Entry(day(0), 8_000, 15_000, 10_000, 10_000), rows[0], rows))
  return out

def test_random_priority_is_reproducible_with_same_seed():
  cands = many_same_day(8)
  a = run_portfolio(cands, CAPITAL, 3, 'random', seed=5)
  b = run_portfolio(cands, CAPITAL, 3, 'random', seed=5)
  assert [x.code for x in a.accepted] == [x.code for x in b.accepted]

def test_random_priority_changes_choice_across_seeds():
  cands = many_same_day(8)
  picks = {tuple(x.code for x in run_portfolio(cands, CAPITAL, 3, 'random', seed=s).accepted) for s in range(10)}
  assert len(picks) > 1

def test_random_baseline_returns_sorted_values_per_seed():
  values = random_baseline(many_same_day(8), CAPITAL, 3, 'B', range(20))
  assert len(values) == 20 and values == sorted(values)

def test_percentile_and_rank():
  values = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
  assert percentile(values, 50) == 0.5 and percentile(values, 100) == 0.9
  assert rank_pct(values, 0.5) == 50.0 and rank_pct(values, 2.0) == 100.0

# ── 수수료 · 세금 ──

def test_summary_default_subtracts_costs():
  result = run_portfolio([cand('A', 0)], CAPITAL, max_positions=3)
  gross = summarize(result, CAPITAL, buy_cost=0, sell_cost=0).pnl
  net = summarize(result, CAPITAL).pnl
  # 투입 100만 원 → 매도 대금 약 113.5만 원. 매수 0.05% + 매도 0.25% 만큼 줄어든다
  assert round(gross) == 135_000
  assert round(gross - net) == round(1_000_000 * 0.0005 + 1_135_000 * 0.0025)

# ── 경과일 우선순위 ──

def test_elapsed_priority_takes_shortest_elapsed_first():
  def with_since(code: str, since_offset: int) -> Candidate:
    c = cand(code, 10)
    return c._replace(entry=c.entry._replace(armed_since=day(since_offset)))
  cands = [with_since('A', 0), with_since('B', 8), with_since('C', 5)]   # 경과일 10 · 2 · 5일
  result = run_portfolio(cands, CAPITAL, max_positions=2, priority='elapsed')
  assert [a.code for a in result.accepted] == ['B', 'C']

def test_elapsed_priority_puts_unknown_last():
  cands = [cand('A', 10), cand('B', 10)._replace(entry=cand('B', 10).entry._replace(armed_since=day(9)))]
  result = run_portfolio(cands, CAPITAL, max_positions=1, priority='elapsed')
  assert [a.code for a in result.accepted] == ['B']

def test_sort_key_accepts_function_priority():
  from rn.portfolio import sort_key
  from datetime import date
  from rn.fill import Entry
  cands = [Candidate(code, Entry(date(2024, 1, 3), 1, 2, 1, 1), {}, []) for code in ('B', 'A')]
  assert [c.code for c in sorted(cands, key=sort_key(lambda c: c.code, 0))] == ['A', 'B']
