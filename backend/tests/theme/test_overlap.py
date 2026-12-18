# 두 트랙 겹쳐 보기: A만 · A→B · B만
from datetime import date

from theme.overlap import count_kinds, spike_kind, trend_kind
from theme.spike import Spike
from theme.trend import Trend

TREND = Trend('000001', date(2026, 1, 1), date(2026, 3, 1), date(2026, 3, 31), 0.8, ())

def spike(code: str, day: date) -> Spike:
  return Spike(code, day, 0.2, 60_000_000_000)

def test_spike_inside_same_code_trend_is_a_to_b():
  assert spike_kind(spike('000001', date(2026, 2, 1)), [TREND]) == 'A→B'
  assert spike_kind(spike('000001', date(2026, 4, 1)), [TREND]) == 'A만'
  assert spike_kind(spike('000002', date(2026, 2, 1)), [TREND]) == 'A만'

def test_trend_without_spike_is_b_only():
  assert trend_kind(TREND, []) == 'B만'
  assert trend_kind(TREND, [spike('000001', date(2026, 3, 31))]) == 'A→B'

def test_count_kinds():
  spikes = [spike('000001', date(2026, 2, 1)), spike('000002', date(2026, 2, 1))]
  assert count_kinds(spikes, [TREND]) == {'A만': 1, 'A→B': 1, 'B만': 0}
