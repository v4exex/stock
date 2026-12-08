# 일별 평가금액 곡선과 최대 낙폭 (rn기법.md 9절, 백테스트용). 순수 함수
# 평가금액 = 원금 + 거래별 (실현 현금흐름 + 보유 주수 × 그날 종가). 매수 · 매도 비용은 현금흐름에만 반영한다
from bisect import bisect_right
from datetime import date
from fractions import Fraction
from typing import NamedTuple

from rn_position import Trade

class Series(NamedTuple):
  dates: list[date]
  closes: list[int]

class Drawdown(NamedTuple):
  depth: float          # 고점 대비 최대 하락률 (0 이하)
  peak_date: date | None
  trough_date: date | None

def close_series(rows: list[dict]) -> Series:
  return Series([r['stck_bsop_date'] for r in rows], [r['stck_clpr'] for r in rows])

def close_on(series: Series, day: date) -> int | None:
  # 그날 이하에서 가장 가까운 종가 (거래정지일 등 일봉이 없는 날은 직전 종가)
  i = bisect_right(series.dates, day) - 1
  return series.closes[i] if i >= 0 else None

def _flows(trades: tuple[Trade, ...], buy_cost: float, sell_cost: float) -> list[tuple[date, float, Fraction]]:
  # (날짜, 현금 변화, 주수 변화). 날짜순
  buys = [(b.date, -b.amount * (1 + buy_cost), Fraction(b.amount, b.price)) for t in trades for b in t.buys]
  exits = [(e.date, float(e.qty) * e.price * (1 - sell_cost), -e.qty) for t in trades for e in t.exits]
  return sorted(buys + exits, key=lambda f: f[0])

def pnl_by_day(trades: tuple[Trade, ...], series: Series, days: list[date], buy_cost: float = 0.0, sell_cost: float = 0.0) -> list[float]:
  # 날짜마다 (그날까지의 현금흐름 합 + 남은 주수 × 종가). 첫 매수 전은 0, 청산 뒤는 확정 손익
  flows = _flows(trades, buy_cost, sell_cost)
  cash, qty, i, out = 0.0, Fraction(0), 0, []
  for day in days:
    while i < len(flows) and flows[i][0] <= day:
      cash, qty, i = cash + flows[i][1], qty + flows[i][2], i + 1
    close = close_on(series, day) if qty else 0
    out.append(cash + float(qty) * (close or 0))
  return out

def equity_curve(positions: list[tuple[tuple[Trade, ...], Series]], days: list[date], capital: int,
                 buy_cost: float = 0.0, sell_cost: float = 0.0) -> list[float]:
  # positions: (한 신호의 거래들, 그 종목의 종가 시계열). days와 같은 길이의 평가금액 목록
  total = [float(capital)] * len(days)
  for trades, series in positions:
    total = [t + p for t, p in zip(total, pnl_by_day(trades, series, days, buy_cost, sell_cost))]
  return total

def max_drawdown(days: list[date], equity: list[float]) -> Drawdown:
  # 고점 대비 가장 깊은 하락. 하락이 없으면 depth 0
  peak, peak_day, worst = float('-inf'), None, Drawdown(0.0, None, None)
  for day, value in zip(days, equity):
    if value > peak:
      peak, peak_day = value, day
    depth = value / peak - 1
    if depth < worst.depth:
      worst = Drawdown(depth, peak_day, day)
  return worst
