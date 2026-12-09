# RN선의 상태 처리 (rn기법.md 6절). 일봉을 날짜순으로 넘기며 선별 '대기' 여부와 체결 신호를 구한다. 순수 함수
from typing import Any, Iterable, NamedTuple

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
  armed_since: Any = None   # 그 선의 상단(조건 성립가)을 마지막으로 터치한 날 (경과일 = date - armed_since)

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

def _expire(armed: Armed, since: dict, today, max_days: int | None) -> Armed:
  # 마지막 상단 터치 뒤 max_days일을 넘긴 선은 대기에서 푼다 (max_days가 None이면 제한 없음)
  if max_days is None:
    return armed
  return Armed(lower for lower in armed if (today - since[lower]).days <= max_days)

def _step_day(armed: Armed, since: dict, candle: Candle, pairs: list[tuple[int, int]], max_days: int | None) -> tuple[Armed, dict, list[Signal]]:
  # 하루치. (대기 선, 선별 마지막 상단 터치일, 그날의 신호). 상단을 다시 터치하면 터치일이 새로 정해진다
  armed = _expire(armed, since, candle.date, max_days)
  results = [(upper, lower, *_step_line(lower in armed, candle, upper, lower)) for upper, lower in pairs]
  next_armed = Armed(lower for _, lower, is_armed, _ in results if is_armed)
  signals = [Signal(candle.date, lower, upper, zone_price(lower), since.get(lower)) for upper, lower, _, filled in results if filled]
  touched = {lower for upper, lower, is_armed, _ in results if is_armed and candle.high >= arm_price(upper)}
  next_since = {lower: candle.date if lower in touched else since[lower] for lower in next_armed}
  return next_armed, next_since, signals

def scan(candles: Iterable[Candle], armed: Armed = Armed(), max_days: int | None = None) -> tuple[list[Signal], Armed]:
  # 날짜순 일봉 → (체결 신호 목록, 마지막 날의 대기 선). armed로 이전 상태를 이어 받을 수 있다 (이어받은 선의 터치일은 첫 일봉 날짜로 본다)
  # max_days: 대기 유효기간(ARM_MAX_DAYS, 6절). 마지막 상단 터치 뒤 이 일수를 넘기면 대기가 풀린다. None이면 제한 없음
  candles = list(candles)
  pairs = _pairs_for(candles, armed)
  since = {lower: candles[0].date for lower in armed} if candles else {}
  signals: list[Signal] = []
  for candle in candles:
    armed, since, day_signals = _step_day(armed, since, candle, pairs, max_days)
    signals += day_signals
  return signals, armed

def last_touch_date(candles: Iterable[Candle], upper: int):
  # 상단 선 upper의 조건 성립가(U × 0.96)에 마지막으로 닿은 날. 닿은 날이 없으면 None
  trigger = arm_price(upper)
  return max((c.date for c in candles if c.high >= trigger), default=None)
