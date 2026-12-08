# RN선의 상태 처리 (rn기법.md 6절). 일봉을 날짜순으로 넘기며 선별 '대기' 여부와 체결 신호를 구한다. 순수 함수
from typing import Any, Iterable, NamedTuple

from rn_price import arm_price, line_pairs, zone_price

class Candle(NamedTuple):
  date: Any
  high: int
  low: int

class Signal(NamedTuple):
  date: Any
  lower: int   # 체결 신호가 난 선 L
  upper: int   # 그 선의 위쪽 선 U
  zone_price: int

Armed = frozenset[int]  # 대기 중인 선 L의 집합

def _pairs_for(candles: list[Candle], armed: Armed) -> list[tuple[int, int]]:
  # 가장 높은 고가(또는 이어받은 대기 선) 바로 위 선까지의 (U, L). 사다리 간격이 2배 미만이라 2배면 충분하다
  top = max([c.high for c in candles] + list(armed), default=0)
  return line_pairs(top * 2)

def _step_line(armed: bool, candle: Candle, upper: int, lower: int) -> tuple[bool, bool]:
  # 선 하나, 하루치. (대기 여부, 체결 여부)를 돌려준다
  if armed and candle.low <= zone_price(lower):
    return False, True    # 1차 매수 구간 진입 → 체결, 대기 해제
  if candle.high >= arm_price(upper):
    return True, False    # 상단 -4% 터치 → 대기 (같은 날 하단도 닿았으면 체결은 기록하지 않는다)
  return armed, False

def _step_day(armed: Armed, candle: Candle, pairs: list[tuple[int, int]]) -> tuple[Armed, list[Signal]]:
  results = [(upper, lower, *_step_line(lower in armed, candle, upper, lower)) for upper, lower in pairs]
  next_armed = Armed(lower for _, lower, is_armed, _ in results if is_armed)
  signals = [Signal(candle.date, lower, upper, zone_price(lower)) for upper, lower, _, filled in results if filled]
  return next_armed, signals

def scan(candles: Iterable[Candle], armed: Armed = Armed()) -> tuple[list[Signal], Armed]:
  # 날짜순 일봉 → (체결 신호 목록, 마지막 날의 대기 선). armed로 이전 상태를 이어 받을 수 있다
  candles = list(candles)
  pairs = _pairs_for(candles, armed)
  signals: list[Signal] = []
  for candle in candles:
    armed, day_signals = _step_day(armed, candle, pairs)
    signals += day_signals
  return signals, armed

def last_touch_date(candles: Iterable[Candle], upper: int):
  # 상단 선 upper의 조건 성립가(U × 0.96)에 마지막으로 닿은 날. 닿은 날이 없으면 None
  trigger = arm_price(upper)
  return max((c.date for c in candles if c.high >= trigger), default=None)
