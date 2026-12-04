# "신호 후 미매수" 추적 (rn기법.md 7절). 체결 신호가 난 선을 기억하고, 기법상 반등이 나오면 지운다. 순수 함수
from collections import defaultdict
from decimal import Decimal
from typing import Iterable

from rn_config import REBOUND_PCT
from rn_state import Candle, Signal

Missed = dict[int, int]  # 신호 난 선 L → 신호 후 최저 저가 (신호 당일 저가부터)

def _is_rebound(candle: Candle, lowest: int) -> bool:
  # 신호 후 전날까지의 최저 저가 대비 오늘 고가가 +15% 이상
  return Decimal(candle.high) >= Decimal(lowest) * (1 + REBOUND_PCT)

def _step_missed(missed: Missed, candle: Candle, signaled: Iterable[int]) -> Missed:
  # 하루치. 반등한 선은 지우고, 남은 선은 오늘 저가를 최저 저가에 반영한다(다음 날부터 쓰인다). 오늘 신호 난 선은 비교 없이 추가
  kept = {lower: min(lowest, candle.low) for lower, lowest in missed.items() if not _is_rebound(candle, lowest)}
  return kept | {lower: candle.low for lower in signaled}

def _lowers_by_date(signals: Iterable[Signal]) -> dict:
  by_date = defaultdict(list)
  for signal in signals:
    by_date[signal.date].append(signal.lower)
  return by_date

def track_missed(candles: Iterable[Candle], signals: Iterable[Signal], missed: Missed | None = None) -> Missed:
  # 날짜순 일봉과 scan이 낸 신호 → 마지막 날의 신호 후 미매수 선. missed로 이전 상태를 이어 받을 수 있다
  by_date = _lowers_by_date(signals)
  missed = dict(missed or {})
  for candle in candles:
    missed = _step_missed(missed, candle, by_date[candle.date])
  return missed
