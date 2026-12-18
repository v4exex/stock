# 두 트랙 겹쳐 보기 (spec/06 1단계). 순수 함수
# A에만 → 하루짜리 / A에서 B로 → 새 주도 테마 / B에만 → 실적 · 수급형
from theme.spike import Spike
from theme.trend import Trend

def in_trend(spike: Spike, trend: Trend) -> bool:
  return spike.code == trend.code and trend.start <= spike.day <= trend.end

def spike_kind(spike: Spike, all_trends: list[Trend]) -> str:
  return 'A→B' if any(in_trend(spike, t) for t in all_trends) else 'A만'

def trend_kind(trend: Trend, all_spikes: list[Spike]) -> str:
  return 'A→B' if any(in_trend(s, trend) for s in all_spikes) else 'B만'

def count_kinds(all_spikes: list[Spike], all_trends: list[Trend]) -> dict[str, int]:
  # 급등일 기준 'A만' · 'A→B'(급등일 수), 추세 기준 'B만'(추세 수)
  kinds = [spike_kind(s, all_trends) for s in all_spikes]
  return {
    'A만': kinds.count('A만'),
    'A→B': kinds.count('A→B'),
    'B만': sum(1 for t in all_trends if trend_kind(t, all_spikes) == 'B만'),
  }
