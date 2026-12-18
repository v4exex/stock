# 트랙 A(하루 급등): 등락률 · 거래대금 조건, 거래정지 · 분할일 제외
from datetime import date, timedelta

from theme.spike import day_change, is_spike, spikes

BIG = 60_000_000_000  # 600억

def bar(day: int, close: int, vrss: int | None, value: int = BIG, vol: int = 1000) -> dict:
  return {'stck_bsop_date': date(2026, 3, 1) + timedelta(days=day), 'stck_clpr': close, 'prdy_vrss': vrss,
          'acml_tr_pbmn': value, 'acml_vol': vol}

def test_day_change_uses_base_price_or_prev_close():
  assert day_change(bar(0, 10000, 0), bar(1, 11500, 1500)) == 0.15
  assert day_change(bar(0, 10000, 0), bar(1, 12000, None)) == 0.2

def test_spike_needs_change_and_value():
  prev = bar(0, 10000, 0)
  assert is_spike(prev, bar(1, 11500, 1500))
  assert not is_spike(prev, bar(1, 11400, 1400))                 # +14%
  assert not is_spike(prev, bar(1, 11500, 1500, value=BIG // 2))  # 300억

def test_halted_and_split_days_are_not_spikes():
  prev = bar(0, 10000, 0)
  assert not is_spike(prev, bar(1, 11500, 1500, vol=0))
  # 기준가(종가 − prdy_vrss) 2,000이 전날 종가 10,000과 크게 어긋나면 분할일
  assert not is_spike(prev, bar(1, 3000, 1000))

def test_spikes_only_since_and_skip_first_row():
  rows = [bar(0, 10000, 3000), bar(1, 11500, 1500), bar(2, 11500, 0), bar(3, 13800, 2300)]
  assert [s.day for s in spikes('000001', rows, since=date(2026, 3, 3))] == [date(2026, 3, 4)]
  assert [s.day for s in spikes('000001', rows, since=date(2026, 3, 1))] == [date(2026, 3, 2), date(2026, 3, 4)]
