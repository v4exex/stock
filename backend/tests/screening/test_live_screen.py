# 장중 조회: 확정 일봉 + 오늘 장중 봉 합치기와 후보 계산 (네트워크 · DB 없음)
from datetime import date, timedelta

from screening.live_screen import fetch_live_bars, screen_now, with_live_bar

START = date(2026, 1, 1)
FALLING = [(97000, 90000, 95000), (90000, 82000, 83000)]  # 100,000선 -4% 터치 뒤 83,000 (75,000선 예약가 78,000까지 6%)

def make_rows(bars):
  return [{'stck_bsop_date': START + timedelta(days=i), 'stck_hgpr': h, 'stck_lwpr': l, 'stck_clpr': c,
           'prdy_vrss': 0, 'acml_vol': 1000} for i, (h, l, c) in enumerate(bars)]

def test_with_live_bar_appends_and_replaces_same_day_row():
  rows = make_rows(FALLING)  # START, START+1
  live = {**rows[1], 'stck_clpr': 80000}
  merged = with_live_bar(rows[:1], live)
  assert [r['stck_bsop_date'] for r in merged] == [START, START + timedelta(days=1)]
  replaced = with_live_bar(rows, live)  # 이미 저장돼 있던 반쪽 행은 장중 봉으로 바뀐다
  assert len(replaced) == 2 and replaced[-1]['stck_clpr'] == 80000

def test_fetch_live_bars_collects_bars_and_failures():
  today = START
  def fetch(code, start, end):
    if code == 'BAD':
      raise RuntimeError('x')
    return [] if code == 'HOLIDAY' else [{'stck_bsop_date': today, 'stck_clpr': 1}, {'stck_bsop_date': today - timedelta(days=1)}]
  bars, failed = fetch_live_bars(['OK', 'BAD', 'HOLIDAY'], today, fetch=fetch)
  assert list(bars) == ['OK'] and bars['OK']['stck_clpr'] == 1
  assert failed == ['BAD']

def test_screen_now_uses_live_bar_as_latest_price():
  rows = make_rows(FALLING)
  confirmed, live = rows[:1], rows[1]  # 첫날까지 확정, 둘째 날은 장중 봉 (83,000)
  today = live['stck_bsop_date']
  found = screen_now([{'code': 'A', 'name': 'a', 'market_cap': 5000}], {'A': confirmed}, {'A': live}, today)
  assert [f['code'] for f in found] == ['A']
  assert (found[0]['close'], found[0]['candidate'].lower) == (83000, 75000)

def test_screen_now_skips_stock_without_live_bar():
  rows = make_rows(FALLING)
  found = screen_now([{'code': 'A', 'name': 'a', 'market_cap': 5000}], {'A': rows[:1]}, {}, rows[1]['stck_bsop_date'])
  assert found == []

def test_screen_now_limit_base_is_previous_confirmed_close():
  rows = make_rows(FALLING)  # 첫날 종가 95,000, 둘째 날(장중) 83,000
  found = screen_now([{'code': 'A', 'name': 'a', 'market_cap': 5000}], {'A': rows[:1]}, {'A': rows[1]}, rows[1]['stck_bsop_date'])
  assert (found[0]['close'], found[0]['limit_base']) == (83000, 95000)
