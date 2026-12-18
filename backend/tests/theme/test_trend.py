# 트랙 B(몇 달 추세): 60거래일 상승률 · 신고가 · 거래대금 증가 · 오른 날 비율, 겹치는 구간은 하나로
from datetime import date, timedelta

from theme.config import B_WINDOW
from theme.trend import gain_ok, group_hits, is_trend_day, new_high, trends, up_ratio_ok, value_surge

def series(closes: list[int], values: list[int] | None = None) -> list[dict]:
  # 날짜 · 종가 · 고가(=종가) · 거래대금. prdy_vrss는 전날 종가와 맞춰 분할로 보이지 않게
  values = values or [100] * len(closes)
  return [
    {'stck_bsop_date': date(2025, 1, 1) + timedelta(days=i), 'stck_clpr': c, 'stck_hgpr': c,
     'prdy_vrss': c - closes[i - 1] if i else 0, 'acml_tr_pbmn': v, 'acml_vol': 1000}
    for i, (c, v) in enumerate(zip(closes, values))
  ]

FLAT = 80                      # 상승 전 횡보 거래일
RISE = B_WINDOW                # 계단식 상승 거래일 (60일보다 길면 '상승 전 20일'도 상승 구간이 되어 거래대금 조건이 꺼진다)

def rising() -> list[dict]:
  # 80일 횡보(10,000 근처) → 60일 동안 하루 +1%씩(거래대금 3배)
  flat = [10000 + (i % 2) * 10 for i in range(FLAT)]
  up = [round(10010 * 1.01 ** (i + 1)) for i in range(RISE)]
  return series(flat + up, [100] * FLAT + [300] * RISE)

def test_steady_rise_is_trend_day():
  rows = rising()
  i = len(rows) - 1
  assert gain_ok(rows, i) and new_high(rows, i) and up_ratio_ok(rows, i) and value_surge(rows, i)
  assert is_trend_day(rows, i)

def test_flat_is_not_trend_day():
  rows = series([10000 + (i % 2) * 10 for i in range(200)])
  assert not is_trend_day(rows, 199)

def test_one_day_jump_fails_up_ratio():
  # 59일 보합 뒤 하루 +60%: 상승률은 넘지만 오른 날 비율이 모자란다
  rows = series([10000] * 120 + [16000])
  assert gain_ok(rows, 120) and not up_ratio_ok(rows, 120)

def test_group_hits_merges_close_or_overlapping_hits():
  rows = rising()
  last = len(rows) - 1
  assert group_hits(rows, [last - 30, last - 25, last]) == [[last - 30, last - 25, last]]

def test_trends_returns_one_trend_with_start_in_flat_zone():
  rows = rising()
  found = trends('000001', rows, since=rows[0]['stck_bsop_date'])
  assert len(found) == 1
  t = found[0]
  assert t.start <= rows[FLAT]['stck_bsop_date'] < t.first_hit <= t.end == rows[-1]['stck_bsop_date']
  assert t.gain > 0.5 and len(t.top_value_days) == 3
