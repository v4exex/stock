# Envelope(20,20) 하단과 근접 판정 (screening.envelope). 순수 함수
from screening.envelope import envelope_fields, envelope_lower

def closes(values):
  return [{'stck_clpr': v} for v in values]

def test_lower_is_20_day_average_times_0_8():
  assert envelope_lower(closes([1000] * 5 + [100_000] * 20)) == 80_000   # 마지막 20개만 쓴다
  assert envelope_lower(closes([100_000] * 19)) is None                  # 20개가 안 되면 없음

def test_near_means_within_5_percent_above_or_below():
  rows = closes([100_000] * 20)   # 하단 80,000
  assert envelope_fields(rows, 84_000)['env_near'] is True    # +5.0%
  assert envelope_fields(rows, 76_000)['env_near'] is True    # -5.0%
  assert envelope_fields(rows, 84_100)['env_near'] is False   # +5.1%
  assert envelope_fields(closes([100_000] * 3), 80_000) == {'env_lower': None, 'env_near': False}
