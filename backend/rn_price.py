# RN선 만들기와 가격 계산 (rn기법.md 3 · 4절). 모두 순수 함수
from decimal import Decimal
from itertools import count, takewhile

from rn_config import ARM_PCT, LADDER, MIN_LINE, SECOND_BUY_LEVELS, ZONE_PCT
from tick import ceil_to_tick, floor_to_tick

def _all_lines():
  # 1,000 / 1,500 / 2,000 / 3,000 / 5,000 / 7,500 / 10,000 / ... 끝없이
  for n in count(3):
    for step in LADDER:
      yield int(step * 10**n)

def rn_lines(upto: int) -> list[int]:
  # upto 이하의 RN선. 1,000원 미만 선은 만들지 않는다
  return [line for line in takewhile(lambda line: line <= upto, _all_lines()) if line >= MIN_LINE]

def line_pairs(upto: int) -> list[tuple[int, int]]:
  # (위쪽 선 U, 바로 아래 선 L)
  lines = rn_lines(upto)
  return list(zip(lines[1:], lines[:-1]))

def arm_price(upper: int) -> int:
  # 조건 성립가 U × 0.96, 호가 올림
  return ceil_to_tick(upper * ARM_PCT)

def zone_price(lower: int) -> int:
  # 1차 매수가 L × 1.04, 호가 내림
  return floor_to_tick(lower * ZONE_PCT)

def second_buy_prices(fill_price: int) -> tuple[int, ...]:
  # 2차 3분할 매수가: 1차 실제 체결가 × 0.83 / 0.80 / 0.77, 호가 내림
  return tuple(floor_to_tick(Decimal(fill_price) * level) for level in SECOND_BUY_LEVELS)
