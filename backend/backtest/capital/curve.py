# 포지션 하나의 일별 손익 · 평가금액 · 투입 원가 배열 (rn기법.md 15-2절, 백테스트용). 순수 함수
# 포트폴리오 합계를 날짜마다 빠르게 더하려고 포지션마다 배열로 만들어 둔다 (rn_equity는 신호 하나의 손익 곡선을 따로 계산한다)
from bisect import bisect_left
from datetime import date
from typing import NamedTuple

from rn.config import BUY_COST_RATE, SELL_COST_RATE
from rn.equity import Series, close_on
from rn.position import Trade

COSTS = (float(BUY_COST_RATE), float(SELL_COST_RATE))   # (매수 비용률, 매도 비용률)
HELD = 1e-9                                              # 이보다 작은 주수는 다 판 것으로 본다

class Holding(NamedTuple):
  # 한 포지션: 매수 · 청산 기록과 그 종목의 일봉 · 종가 시계열
  code: str
  rows: list[dict]
  series: Series
  buys: tuple[tuple[date, int, int], ...]       # (날짜, 가격, 금액)
  exits: tuple[tuple[date, int, float], ...]    # (날짜, 가격, 주수)
  closed: bool

class Curve(NamedTuple):
  first: int            # days에서 첫 매수일의 위치
  last: int             # 마지막 청산일(청산 전이면 마지막 날)의 위치
  pnl: list[float]      # first..last의 평가 손익 (실현 현금 + 보유 주수 × 종가)
  mv: list[float]       # 평가금액 (보유 주수 × 종가)
  cost: list[float]     # 들고 있는 몫의 원가
  holding: bool         # 마지막에도 들고 있는가

def holding_of(code: str, rows: list[dict], series: Series, trade: Trade) -> Holding:
  buys = tuple((b.date, b.price, b.amount) for b in trade.buys)
  exits = tuple((e.date, e.price, float(e.qty)) for e in trade.exits)
  return Holding(code, rows, series, buys, exits, trade.closed)

def _events(h: Holding) -> list[tuple]:
  # (날짜, 종류 0 매수 · 1 매도, 금액 또는 가격, 주수). 날짜순
  buys = [(b[0], 0, b[2], b[2] / b[1]) for b in h.buys]
  exits = [(e[0], 1, e[1], e[2]) for e in h.exits]
  return sorted(buys + exits)

def _apply(state: tuple[float, float, float], event: tuple, buy_cost: float, sell_cost: float) -> tuple[float, float, float]:
  # state = (현금 변화, 보유 주수, 원가). 매도는 원가를 파는 비율만큼 덜어 낸다
  cash, qty, cost = state
  _, kind, amount, shares = event
  if kind == 0:
    return cash - amount * (1 + buy_cost), qty + shares, cost + amount
  return cash + shares * amount * (1 - sell_cost), qty - shares, cost - (cost * shares / qty if qty else 0)

def _span(h: Holding, days: list[date]) -> tuple[int, int]:
  n = len(days)
  last_exit = max((e[0] for e in h.exits), default=None) if h.closed else None
  return min(bisect_left(days, h.buys[0][0]), n - 1), (min(bisect_left(days, last_exit), n - 1) if last_exit else n - 1)

def build_curve(h: Holding, days: list[date], buy_cost: float = COSTS[0], sell_cost: float = COSTS[1]) -> Curve:
  first, last = _span(h, days)
  events, j, state = _events(h), 0, (0.0, 0.0, 0.0)
  pnl, mv, cost = [], [], []
  for idx in range(first, last + 1):
    while j < len(events) and events[j][0] <= days[idx]:
      state, j = _apply(state, events[j], buy_cost, sell_cost), j + 1
    cash, qty, held_cost = state
    value = qty * (close_on(h.series, days[idx]) or 0) if qty > HELD else 0.0
    pnl.append(cash + value)
    mv.append(value)
    cost.append(held_cost)
  return Curve(first, last, pnl, mv, cost, state[1] > HELD)

def totals_of(curves: list[Curve], n: int) -> tuple[list[float], list[float]]:
  # 날짜마다 포지션들의 (평가 손익 합, 평가금액 합). 청산이 끝난 포지션은 확정 손익을 끝까지 유지한다
  pnl, mv = [0.0] * n, [0.0] * n
  for c in curves:
    for i in range(c.first, c.last + 1):
      pnl[i] += c.pnl[i - c.first]
      mv[i] += c.mv[i - c.first]
    if not c.holding:
      for i in range(c.last + 1, n):
        pnl[i] += c.pnl[-1]
  return pnl, mv

def open_at(c: Curve, k: int) -> bool:
  return c.first <= k <= c.last and c.mv[k - c.first] > 0
