# 스크리너: 합성 일봉으로 후보 · 분할 처리 · 기준일 필터를 확인한다
from datetime import date, timedelta

from screening.screener import alert_order, screen_all, screen_stock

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

def test_screen_all_skips_stale_stock():
  near = make_rows(FALLING)
  stale = make_rows(FALLING)[:1]  # 기준일 일봉이 없다
  universe = [{'code': 'N', 'name': 'near', 'market_cap': 5000}, {'code': 'S', 'name': 'stale', 'market_cap': 5000}]
  found = screen_all(universe, {'N': near, 'S': stale}, near[-1]['stck_bsop_date'])
  assert [f['code'] for f in found] == ['N']
  assert found[0]['close'] == 83000
  assert (found[0]['touch_date'], found[0]['days_since_touch']) == (START, 1)

def test_screen_all_sorts_by_days_since_touch_then_market_cap():
  # 터치 1일 전 둘(시총 3,000 · 9,000)과 터치 2일 전 하나(시총 최대). 거리는 정렬에 쓰지 않는다
  fresh = make_rows([(90000, 86000, 88000), (97000, 90000, 95000), (90000, 83000, 85000)])  # 둘째 날 터치
  old = make_rows([(97000, 90000, 95000), (90000, 86000, 88000), (89000, 83000, 84000)])    # 첫날 터치
  universe = [{'code': 'OLD', 'name': 'old', 'market_cap': 90000}, {'code': 'SMALL', 'name': 's', 'market_cap': 3000},
              {'code': 'BIG', 'name': 'b', 'market_cap': 9000}]
  rows = {'OLD': old, 'SMALL': fresh, 'BIG': fresh}
  found = screen_all(universe, rows, old[-1]['stck_bsop_date'])
  assert [f['code'] for f in found] == ['BIG', 'SMALL', 'OLD']

def test_screen_all_marks_envelope_near():
  # 18일 동안 97,500 근처(상단 100,000 -4% 터치) → 83,000 · 81,000. 20일 평균 95,950 × 0.8 = 하단 76,760, 예약가 78,000은 +1.6%
  rows = make_rows([(98000, 96500, 97500)] * 18 + [(90000, 82000, 83000), (84000, 80000, 81000)])
  found = screen_all([{'code': 'E', 'name': 'e', 'market_cap': 5000}], {'E': rows}, rows[-1]['stck_bsop_date'])
  assert found[0]['candidate'].zone_price == 78000
  assert (found[0]['env_lower'], found[0]['env_near']) == (76760, True)

def test_short_history_has_no_envelope():
  rows = make_rows(FALLING)
  found = screen_all([{'code': 'A', 'name': 'a', 'market_cap': 5000}], {'A': rows}, rows[-1]['stck_bsop_date'])
  assert (found[0]['env_lower'], found[0]['env_near']) == (None, False)

def test_envelope_near_comes_first_then_usual_order():
  base = {'days_since_touch': 1, 'market_cap': 9000, 'env_near': False}
  found = [{**base, 'code': 'FRESH'}, {**base, 'code': 'NEAR', 'days_since_touch': 30, 'market_cap': 1000, 'env_near': True},
           {**base, 'code': 'OLD', 'days_since_touch': 5}]
  assert [f['code'] for f in sorted(found, key=alert_order)] == ['NEAR', 'FRESH', 'OLD']

def test_halted_today_is_skipped():
  rows = make_rows(FALLING)
  rows[-1]['acml_vol'] = 0
  assert screen_all([{'code': 'H', 'name': 'halt', 'market_cap': 5000}], {'H': rows}, rows[-1]['stck_bsop_date']) == []

def test_screen_all_limit_base_is_close_for_confirmed_screen():
  rows = make_rows(FALLING)
  found = screen_all([{'code': 'A', 'name': 'a', 'market_cap': 5000}], {'A': rows}, rows[-1]['stck_bsop_date'])
  assert found[0]['limit_base'] == found[0]['close'] == 83000
