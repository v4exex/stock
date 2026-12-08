from datetime import date, timedelta

from rn_fill import Entry
from rn_portfolio import Candidate
from rn_universe_at import apply_universe, market_cap_at, tier_at

START = date(2024, 1, 1)
BIG = 200_000_000_000   # 거래대금 2,000억 (기준 1,500억 이상)

def day(i: int) -> date:
  return START + timedelta(days=i)

def bar(i: int, close: int, value: int = 0) -> dict:
  return {'stck_bsop_date': day(i), 'stck_clpr': close, 'acml_tr_pbmn': value, 'stck_oprc': close, 'stck_hgpr': close, 'stck_lwpr': close, 'acml_vol': 1}

def cand(code: str, rows: list[dict], entry_day: int) -> Candidate:
  entry = Entry(day(entry_day), 8_000, 15_000, 10_000, 10_000)
  return Candidate(code, entry, rows[entry_day], rows)

def test_market_cap_scales_with_close():
  rows = [bar(0, 5_000), bar(1, 10_000)]   # 지금(마지막 종가 10,000) 시총 4,000억 → 처음에는 2,000억
  assert market_cap_at(4_000, rows, day(0)) == 2_000 and market_cap_at(4_000, rows, day(1)) == 4_000

def test_market_cap_none_without_data():
  assert market_cap_at(4_000, [], day(0)) is None
  assert market_cap_at(4_000, [bar(5, 10_000)], day(0)) is None   # 그날 이전 종가가 없다

def test_tier_at_large_needs_no_volume():
  rows = [bar(0, 10_000), bar(1, 10_000)]
  assert tier_at(150_000, rows, day(1)) == 'large'

def test_tier_at_mid_needs_big_volume_within_year():
  assert tier_at(20_000, [bar(0, 10_000), bar(1, 10_000)], day(1)) is None
  assert tier_at(20_000, [bar(0, 10_000, BIG), bar(1, 10_000)], day(1)) == 'mid'

def test_tier_at_uses_past_market_cap():
  rows = [bar(0, 5_000, BIG), bar(1, 10_000, BIG)]   # 지금 4,000억이지만 과거에는 2,000억이라 제외
  assert tier_at(4_000, rows, day(0)) is None and tier_at(4_000, rows, day(1)) == 'mid'

def test_tier_at_excludes_price_at_or_below_1000():
  assert tier_at(150_000, [bar(0, 1_000), bar(1, 1_000)], day(1)) is None

def test_apply_universe_sets_tier_and_filters():
  rows = [bar(0, 10_000, BIG), bar(1, 10_000), bar(2, 10_000), bar(3, 10_000)]
  kept = apply_universe([cand('A', rows, 2), cand('B', rows, 2), cand('C', rows, 2)], {'A': 20_000, 'B': 1_000, 'C': 150_000})
  assert [(c.code, c.tier) for c in kept] == [('A', 'mid'), ('C', 'large')]

def test_apply_universe_drops_unknown_market_cap():
  rows = [bar(0, 10_000, BIG), bar(1, 10_000), bar(2, 10_000)]
  assert apply_universe([cand('A', rows, 2)], {}) == []

def test_apply_universe_judges_on_day_before_entry():
  rows = [bar(0, 10_000), bar(1, 10_000), bar(2, 10_000, BIG)]   # 거래대금이 신호일 당일에만 있다 → 전날 기준이라 제외
  assert apply_universe([cand('A', rows, 2)], {'A': 20_000}) == []
