# "내일 후보" 선택 (rn기법.md 7절). 대기 선 · 신호 후 미매수 선과 오늘 종가로 후보 선 하나를 고른다. 순수 함수
from decimal import Decimal
from typing import Iterable, NamedTuple

from rn_config import CANDIDATE_RANGE
from rn_price import line_pairs, zone_price
from rn_state import Armed

class Candidate(NamedTuple):
  lower: int          # 후보 선 L
  upper: int          # 그 선의 위쪽 선 U
  zone_price: int     # 예약 매수가 L × 1.04
  distance: Decimal   # 종가에서 zone_price까지 내려야 하는 비율 (종가 기준). 이미 아래면 0 이하
  below: bool         # 종가가 이미 zone_price 이하 ("이미 매수가 아래" 표시용)

def _to_candidate(upper: int, lower: int, close: int) -> Candidate:
  zone = zone_price(lower)
  return Candidate(lower, upper, zone, Decimal(close - zone) / close, close <= zone)

def _is_candidate(candidate: Candidate, max_distance: Decimal) -> bool:
  # 거리가 범위 이내. 이미 아래로 마감한 선은 하한 없이 넣는다 (7절)
  return candidate.distance <= max_distance

def pick_candidate(armed: Armed, close: int, missed: Iterable[int] = (), max_distance: Decimal = CANDIDATE_RANGE) -> Candidate | None:
  # 대기 선 + 신호 후 미매수 선 중 후보 조건을 만족하는 것 가운데 종가에 가장 가까운 하나. 없으면 None
  lowers = set(armed) | set(missed)
  top = max({close} | lowers)  # 종가가 많이 내려가도 위쪽 선이 빠지지 않게 한다
  candidates = (_to_candidate(upper, lower, close) for upper, lower in line_pairs(top * 2) if lower in lowers)
  return min((c for c in candidates if _is_candidate(c, max_distance)), key=lambda c: abs(c.distance), default=None)
