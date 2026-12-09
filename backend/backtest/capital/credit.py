# 융자(신용) 모델: 이자 · 담보비율 · 반대매매 (rn기법.md 15-2절, 백테스트용). 순수 함수
# 융자 = max(0, 평가금액 − 자기 자산). 자기 자산 = 원금 + 평가 손익. 담보비율 = 평가금액 ÷ 융자
# 이자율과 반대매매 기준은 임시 가정이다(실제 증권사 규정과 다를 수 있다)
from datetime import date
from typing import NamedTuple

from backtest.capital.curve import COSTS, Curve, Holding, build_curve, open_at, totals_of

class Credit(NamedTuple):
  rate: float = 0.05       # 융자 연 이자율. 선물처럼 이자가 없는 계좌는 0
  trigger: float = 1.40    # 담보비율이 이 아래로 내려가면 반대매매
  target: float = 1.50     # 반대매매로 이 담보비율까지 복구한다

class Liquidated(NamedTuple):
  holdings: list[Holding]
  curves: list[Curve]
  pnl: list[float]
  mv: list[float]
  events: int              # 반대매매로 판 종목 수

def equity_curve(own: int, pnl: list[float], mv: list[float], days: list[date], rate: float) -> tuple[list[float], float]:
  # (융자 이자를 뺀 자기 자산 곡선, 최대 융자 금액)
  equity, interest, max_loan = [], 0.0, 0.0
  for i, (p, m) in enumerate(zip(pnl, mv)):
    base = own + p
    loan = max(0.0, m - base)
    max_loan = max(max_loan, loan)
    gap = (days[i + 1] - days[i]).days if i + 1 < len(days) else 1
    interest += loan * rate * gap / 365
    equity.append(base - interest)
  return equity, max_loan

def shortfall(own: int, pnl: float, mv: float, credit: Credit) -> float:
  # 담보비율이 기준 아래면 평가금액을 얼마 팔아야 복구되는가 (융자가 없거나 기준 이상이면 0)
  loan = mv - (own + pnl)
  if loan <= 0 or mv / loan >= credit.trigger:
    return 0.0
  return (credit.target * loan - mv) / (credit.target - 1)

def sold_at_next_open(h: Holding, days: list[date], k: int) -> Holding | None:
  # k일 종가 기준 반대매매 → 그 종목의 다음 일봉 시가에 남은 물량을 전부 판 포지션. 팔 물량이 없으면 None
  row = next((r for r in h.rows if r['stck_bsop_date'] >= days[k + 1]), None)
  if row is None:
    return None
  sale_day = row['stck_bsop_date']
  buys = tuple(b for b in h.buys if b[0] < sale_day)
  exits = tuple(e for e in h.exits if e[0] < sale_day)
  remain = sum(b[2] / b[1] for b in buys) - sum(e[2] for e in exits)
  if remain <= 1e-9:
    return None
  return h._replace(buys=buys, exits=exits + ((sale_day, row['stck_oprc'], remain),), closed=True)

def _worst_first(curves: list[Curve], k: int) -> list[int]:
  held = [i for i, c in enumerate(curves) if open_at(c, k)]
  return sorted(held, key=lambda i: curves[i].mv[k - curves[i].first] / curves[i].cost[k - curves[i].first] - 1)

def _sell_worst(holdings: list[Holding], curves: list[Curve], days: list[date], k: int, need: float,
                costs: tuple[float, float]) -> tuple[list[Holding], list[Curve], int]:
  # 평가손익률이 나쁜 종목부터 필요한 금액만큼 판다
  holdings, curves, got, sold = list(holdings), list(curves), 0.0, 0
  for i in _worst_first(curves, k):
    if got >= need:
      break
    new = sold_at_next_open(holdings[i], days, k)
    if new is None:
      continue
    got += curves[i].mv[k - curves[i].first]
    holdings[i], curves[i] = new, build_curve(new, days, *costs)
    sold += 1
  return holdings, curves, sold

def liquidate(own: int, holdings: list[Holding], days: list[date], credit: Credit, costs: tuple[float, float] = COSTS) -> Liquidated:
  # 날짜를 앞에서부터 보며 담보비율이 기준 아래면 반대매매. 팔린 종목의 이후 2차 · 익절 기록은 지운다(sold_at_next_open이 팔린 날 이전 기록만 남긴다)
  curves = [build_curve(h, days, *costs) for h in holdings]
  pnl, mv = totals_of(curves, len(days))
  events = 0
  for k in range(len(days) - 1):
    need = shortfall(own, pnl[k], mv[k], credit)
    if need <= 0:
      continue
    holdings, curves, sold = _sell_worst(holdings, curves, days, k, need, costs)
    if sold:
      pnl, mv = totals_of(curves, len(days))
      events += sold
  return Liquidated(holdings, curves, pnl, mv, events)
