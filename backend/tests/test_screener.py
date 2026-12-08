# 스크리너: 합성 일봉으로 후보 · 분할 처리 · 기준일 필터를 확인한다
from datetime import date, timedelta

from screener import screen_all, screen_stock

START = date(2026, 1, 1)

def make_rows(bars: list[tuple]) -> list[dict]:
  # bars: (고가, 저가, 종가[, 전일대비]). 전일대비를 안 주면 전날 종가와 이어지게 계산한다
  rows, prev = [], None
  for i, bar in enumerate(bars):
    high, low, close = bar[:3]
    vrss = bar[3] if len(bar) > 3 else (0 if prev is None else close - prev)
    rows.append({'stck_bsop_date': START + timedelta(days=i), 'stck_hgpr': high, 'stck_lwpr': low,
                 'stck_clpr': close, 'prdy_vrss': vrss, 'acml_vol': 1000})
    prev = close
  return rows

# 100,000선 -4%(96,000)를 터치한 뒤 83,000으로 내려옴 → 75,000선의 예약가 78,000까지 6%
FALLING = [(97000, 90000, 95000), (90000, 82000, 83000)]

def test_candidate_after_touching_upper_then_falling():
  candidate, close, touch = screen_stock(make_rows(FALLING))
  assert close == 83000
  assert touch == START  # 첫날 고가 97,000이 상단 100,000의 -4%(96,000)에 닿았다
  assert (candidate.lower, candidate.upper, candidate.zone_price) == (75000, 100000, 78000)

def test_no_candidate_when_upper_never_touched():
  candidate, _, _ = screen_stock(make_rows([(90000, 85000, 86000), (88000, 82000, 83000)]))
  assert candidate is None

def test_pre_split_history_is_not_used():
  # 위 하락 직후 10:1 분할(기준가 8,300이 아니라 전날 종가 83,000과 어긋남). 분할 전 대기 상태는 버려진다
  rows = make_rows(FALLING + [(8600, 8200, 8300, 100)])
  assert screen_stock(rows)[0] is None

def test_screen_all_skips_stale_stock_and_sorts_by_distance():
  near = make_rows(FALLING)
  far = make_rows([(97000, 90000, 95000), (88000, 84000, 85000)])  # 78,000까지 약 8%
  stale = make_rows(FALLING)[:1]  # 기준일 일봉이 없다
  universe = [{'code': 'F', 'name': 'far'}, {'code': 'N', 'name': 'near'}, {'code': 'S', 'name': 'stale'}]
  rows = {'F': far, 'N': near, 'S': stale}
  found = screen_all(universe, rows, near[-1]['stck_bsop_date'])
  assert [f['code'] for f in found] == ['N', 'F']
  assert found[0]['close'] == 83000
  assert (found[0]['touch_date'], found[0]['days_since_touch']) == (START, 1)

def test_halted_today_is_skipped():
  rows = make_rows(FALLING)
  rows[-1]['acml_vol'] = 0
  assert screen_all([{'code': 'H', 'name': 'halt'}], {'H': rows}, rows[-1]['stck_bsop_date']) == []

def test_screen_all_limit_base_is_close_for_confirmed_screen():
  rows = make_rows(FALLING)
  found = screen_all([{'code': 'A', 'name': 'a'}], {'A': rows}, rows[-1]['stck_bsop_date'])
  assert found[0]['limit_base'] == found[0]['close'] == 83000
