# 한투 open-trading-api strategy_builder 프리셋 10종 중 9종의 진입 · 청산 조건 (비교 백테스트). 순수 함수
# 정의는 vendor/open-trading-api/strategy_builder/strategy_core/preset/*.py의 builder_state(진입 · 청산 · 손절 · 익절)를 따른다
# 신호는 그날 종가로 판정하고, 체결은 trade.py가 다음 거래일 시가로 한다
# 빼거나 바꾼 것 (rn기법.md 15-4절에 이유를 적는다)
#  · 6 돌파 실패: 원본 클래스가 매도 신호만 내는 전략이고 진입 조건이 '종가 < 20일 최고가'(거의 항상 참)라 진입 비교에서 뺀다
#  · 3 52주 신고가: 원본은 한투 현재가 API의 52주 고가(오늘 포함)를 써서 오늘 종가가 넘을 수 없다. 오늘을 뺀 직전 252일 고가로 바꿨다
from typing import Callable, NamedTuple

from backtest.kis_strategies.indicators import (
  Values, both, cross_above, cross_below, disparity, pct_change, prior_max, rolling_std, sma, streak, strong_close_ratio, where)

class Bars(NamedTuple):
  open: list[float]
  high: list[float]
  low: list[float]
  close: list[float]

class Signals(NamedTuple):
  entry: list[bool]   # 그날 종가에 진입 조건이 참인가
  exit: list[bool]    # 그날 종가에 청산 조건이 참인가

class Spec(NamedTuple):
  key: str
  name: str
  signals: Callable[[Bars], Signals]
  stop: float                # 손절 비율 (소수). 진입가 대비
  take: float | None = None  # 익절 비율. None이면 쓰지 않는다

def _golden_cross(b: Bars) -> Signals:
  fast, slow = sma(b.close, 5), sma(b.close, 20)
  return Signals(cross_above(fast, slow), cross_below(fast, slow))

def _momentum(b: Bars) -> Signals:
  roc = [None if v is None else v * 100 for v in pct_change(b.close, 60)]
  return Signals(where(roc, lambda v: v > 30), where(roc, lambda v: v < -20))

def _week52_high(b: Bars) -> Signals:
  high = prior_max(b.high, 252)
  above = [h is not None and c > h for c, h in zip(b.close, high)]
  below = [h is not None and c < h for c, h in zip(b.close, high)]
  return Signals(above, below)

def _consecutive(b: Bars) -> Signals:
  return Signals([n >= 5 for n in streak(b.close, True)], [n >= 5 for n in streak(b.close, False)])

def _disparity(b: Bars) -> Signals:
  d = disparity(b.close, 20)
  return Signals(where(d, lambda v: v < 90), where(d, lambda v: v > 110))

def _strong_close(b: Bars) -> Signals:
  r = strong_close_ratio(b.high, b.low, b.close)
  return Signals([v >= 0.8 for v in r], [v < 0.5 for v in r])

def _change_pct(b: Bars) -> Values:
  return [None if v is None else v * 100 for v in pct_change(b.close, 1)]

def _volatility(b: Bars) -> Signals:
  vol = rolling_std(pct_change(b.close, 1), 10)
  chg = _change_pct(b)
  return Signals(both(where(vol, lambda v: v < 0.02), where(chg, lambda v: v >= 3)), where(chg, lambda v: v <= -3))

def _mean_reversion(b: Bars) -> Signals:
  d = disparity(b.close, 5)
  return Signals(where(d, lambda v: v <= 97), where(d, lambda v: v >= 103))

def _trend_filter(b: Bars) -> Signals:
  ma, chg = sma(b.close, 60), _change_pct(b)
  above = [m is not None and c > m for c, m in zip(b.close, ma)]
  below = [m is not None and c < m for c, m in zip(b.close, ma)]
  up, down = where(chg, lambda v: v > 0), where(chg, lambda v: v < 0)
  return Signals(both(above, up), both(below, down))

SPECS: tuple[Spec, ...] = (
  Spec('golden_cross', '1 골든크로스', _golden_cross, 0.05),
  Spec('momentum', '2 모멘텀', _momentum, 0.05),
  Spec('week52_high', '3 52주 신고가', _week52_high, 0.05, 0.15),
  Spec('consecutive', '4 연속 상승', _consecutive, 0.05),
  Spec('disparity', '5 이격도', _disparity, 0.05, 0.10),
  Spec('strong_close', '7 강한 종가', _strong_close, 0.03, 0.05),
  Spec('volatility', '8 변동성 확장', _volatility, 0.03),
  Spec('mean_reversion', '9 평균회귀', _mean_reversion, 0.03, 0.03),
  Spec('trend_filter', '10 추세 필터', _trend_filter, 0.05),
)
