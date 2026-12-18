# RN선의 상태 처리 (rn기법.md 6절). 일봉을 날짜순으로 넘기며 선별 '대기' 여부와 체결 신호를 구한다. 순수 함수
from functools import reduce
from typing import Any, Iterable, NamedTuple

from rn.config import TOUCH_END_DROP
from rn.price import arm_price, line_pairs, zone_price

class Candle(NamedTuple):
  date: Any
  high: int
  low: int

class Signal(NamedTuple):
  date: Any
  lower: int   # 체결 신호가 난 선 L
  upper: int   # 그 선의 위쪽 선 U
  zone_price: int
  armed_since: Any = None   # 그 선의 상단(조건 성립가)에 가장 최근 닿기 시작한 날 = 최근 터치 구간의 첫날 (경과일 = date - armed_since)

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

class Touch(NamedTuple):
  # 한 선의 상단 터치 기록. 터치 구간 = 조건가에 닿은 뒤 저가가 조건가보다 TOUCH_END_DROP 넘게 내려가기 전까지 [사용자, 2026-12-18]
  start: Any = None      # 최근 터치 구간의 첫날
  last: Any = None       # 마지막으로 닿은 날 (대기 유효기간 계산용)
  active: bool = False   # 구간이 아직 안 끝났는가

def _next_touch(prev: Touch | None, candle: Candle, upper: int) -> Touch:
  # 하루치. 닿았으면 기록하고(끝난 구간이면 새로 시작), 같은 날 저가가 많이 내려갔으면 구간을 끝낸다
  start, last, active = prev or Touch()
  trigger = arm_price(upper)
  if candle.high >= trigger:
    start, last, active = (start if active else candle.date), candle.date, True
  if candle.low <= trigger * (1 - TOUCH_END_DROP):
    active = False
  return Touch(start, last, active)

def _expire(armed: Armed, touches: dict, today, max_days: int | None) -> Armed:
  # 마지막 상단 터치 뒤 max_days일을 넘긴 선은 대기에서 푼다 (max_days가 None이면 제한 없음)
  if max_days is None:
    return armed
  return Armed(lower for lower in armed if (today - touches[lower].last).days <= max_days)

def _step_day(armed: Armed, touches: dict, candle: Candle, pairs: list[tuple[int, int]], max_days: int | None) -> tuple[Armed, dict, list[Signal]]:
  # 하루치. (대기 선, 선별 터치 기록, 그날의 신호). 신호의 armed_since는 그날 이전까지의 최근 터치 구간 첫날
  armed = _expire(armed, touches, candle.date, max_days)
  results = [(upper, lower, *_step_line(lower in armed, candle, upper, lower)) for upper, lower in pairs]
  next_armed = Armed(lower for _, lower, is_armed, _ in results if is_armed)
  signals = [Signal(candle.date, lower, upper, zone_price(lower), touches[lower].start if lower in touches else None) for upper, lower, _, filled in results if filled]
  next_touches = {lower: _next_touch(touches.get(lower), candle, upper) for upper, lower, is_armed, _ in results if is_armed}
  return next_armed, next_touches, signals

def scan(candles: Iterable[Candle], armed: Armed = Armed(), max_days: int | None = None) -> tuple[list[Signal], Armed]:
  # 날짜순 일봉 → (체결 신호 목록, 마지막 날의 대기 선). armed로 이전 상태를 이어 받을 수 있다 (이어받은 선의 터치일은 첫 일봉 날짜로 본다)
  # max_days: 대기 유효기간(ARM_MAX_DAYS, 6절). 마지막 상단 터치 뒤 이 일수를 넘기면 대기가 풀린다. None이면 제한 없음
  candles = list(candles)
  pairs = _pairs_for(candles, armed)
  touches = {lower: Touch(candles[0].date, candles[0].date, False) for lower in armed} if candles else {}
  signals: list[Signal] = []
  for candle in candles:
    armed, touches, day_signals = _step_day(armed, touches, candle, pairs, max_days)
    signals += day_signals
  return signals, armed

def latest_touch_start(candles: Iterable[Candle], upper: int):
  # 상단 선 upper의 조건 성립가(U × 0.96)에 가장 최근 닿기 시작한 날(최근 터치 구간의 첫날). 닿은 날이 없으면 None
  touch = reduce(lambda prev, candle: _next_touch(prev, candle, upper), candles, None)
  return touch.start if touch else None
