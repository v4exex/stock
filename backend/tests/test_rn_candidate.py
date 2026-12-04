# rn기법.md 7절: 켜진 선 · 신호 후 미매수 선 중 15% 이내 + 종가에 가장 가까운 하나. 이미 매수가 아래로 마감해도 후보
from decimal import Decimal

from rn_candidate import pick_candidate

def test_no_lines_gives_none():
  assert pick_candidate(frozenset(), 33_000) is None

def test_picks_armed_line_within_range():
  candidate = pick_candidate(frozenset({30_000, 20_000}), 33_000)
  assert (candidate.lower, candidate.upper, candidate.zone_price) == (30_000, 50_000, 31_200)
  assert candidate.distance == Decimal(33_000 - 31_200) / 33_000
  assert candidate.below is False

def test_range_boundary():
  # 3만 선 zone 31,200: 종가 36,000은 13.3% 이내, 37,000은 15.7%로 밖
  assert pick_candidate(frozenset({30_000}), 36_000).lower == 30_000
  assert pick_candidate(frozenset({30_000}), 37_000) is None

def test_unarmed_line_is_not_candidate():
  assert pick_candidate(frozenset({20_000}), 33_000) is None

def test_closest_line_wins_when_several_in_range():
  # 15% 범위에서는 두 선이 동시에 들어올 수 없어, 범위를 넓혀 확인한다
  candidate = pick_candidate(frozenset({30_000, 20_000}), 36_000, max_distance=Decimal('0.5'))
  assert candidate.lower == 30_000

def test_close_below_zone_price_is_candidate_marked_below():
  candidate = pick_candidate(frozenset(), 29_000, missed={30_000})
  assert (candidate.lower, candidate.zone_price, candidate.below) == (30_000, 31_200, True)
  assert candidate.distance < 0

def test_close_equal_to_zone_price_is_below():
  assert pick_candidate(frozenset(), 31_200, missed={30_000}).below is True

def test_no_lower_limit_for_missed_line():
  # 3만 선 zone 31,200에서 한참 내려가도(종가 21,000) 반등이 나올 때까지 알린다
  assert pick_candidate(frozenset(), 21_000, missed={30_000}).lower == 30_000

def test_lower_line_wins_when_close_drops_to_it():
  # 종가 20,500: 3만 선 zone(31,200)보다 2만 선 zone(20,800)이 더 가깝다 → 아래 선으로 바뀐다
  candidate = pick_candidate(frozenset(), 20_500, missed={30_000, 20_000})
  assert candidate.lower == 20_000

def test_armed_line_with_close_below_zone_is_also_below():
  # 같은 날 상단 · 하단을 함께 터치해 대기로 남은 선 (6절)
  assert pick_candidate(frozenset({30_000}), 30_500).below is True
