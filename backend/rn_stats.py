# 백테스트 집계 (rn기법.md 9절 출력 양식). 순수 함수
from statistics import mean, median
from typing import NamedTuple

from rn_config import BUY_COST_RATE, SELL_COST_RATE
from rn_portfolio import Accepted
from rn_position import scenario_return

MIN_SAMPLE = 30   # 이보다 적은 칸은 결론을 내지 않는다 (9절)

class Stats(NamedTuple):
  closed: int
  open: int
  win_rate: float | None
  mean_return: float | None
  median_return: float | None
  payoff: float | None            # 평균 이익 ÷ |평균 손실|
  avg_hold_days: float | None
  reach: tuple[float, float, float] | None   # 익절 1 · 2 · 3번째 목표(+7 / +13.5 / +20%)까지 간 거래의 비율
  second_rate: float | None       # 2차 매수가 들어간 비율
  rebuy_rate: float | None        # 본절 뒤 재매수(C)가 들어간 비율
  small: bool                     # 표본이 MIN_SAMPLE보다 적다

def _hold_days(a: Accepted) -> int:
  return (a.end - a.trades[0].entry.date).days

def _rate(count: int, total: int) -> float:
  return count / total

def trade_stats(accepted: tuple[Accepted, ...], buy_cost: float = float(BUY_COST_RATE), sell_cost: float = float(SELL_COST_RATE)) -> Stats:
  # 청산이 끝난 신호만 승패 · 수익률에 쓰고, 끝나지 않은 것은 개수만 따로 센다
  done = [a for a in accepted if a.end is not None]
  if not done:
    return Stats(0, len(accepted), None, None, None, None, None, None, None, None, True)
  returns = [scenario_return(a.trades, buy_cost, sell_cost) for a in done]
  wins, losses = [r for r in returns if r > 0], [r for r in returns if r <= 0]
  payoff = mean(wins) / abs(mean(losses)) if wins and losses and mean(losses) != 0 else None
  profit_exits = [sum(1 for t in a.trades for e in t.exits if e.reason == '익절') for a in done]
  n = len(done)
  return Stats(n, len(accepted) - n, _rate(len(wins), n), mean(returns), median(returns), payoff,
               mean(_hold_days(a) for a in done), tuple(_rate(sum(1 for p in profit_exits if p >= k), n) for k in (1, 2, 3)),
               _rate(sum(1 for a in done if len(a.trades[0].buys) > 1), n), _rate(sum(1 for a in done if len(a.trades) > 1), n), n < MIN_SAMPLE)

def stats_lines(label: str, s: Stats) -> list[str]:
  # 사람이 읽는 출력. 표본이 적으면 결론을 내지 않는다고 적는다
  if s.closed == 0:
    return [f'{label}: 청산된 거래 없음 (미청산 {s.open}건)']
  note = ' ※표본 부족, 결론 보류' if s.small else ''
  payoff = f'{s.payoff:.2f}' if s.payoff is not None else '-'
  r1, r2, r3 = s.reach
  return [f'{label}: 청산 {s.closed}건 · 미청산 {s.open}건{note}',
          f'   승률 {s.win_rate:.1%} · 평균 {s.mean_return:+.2%} · 중앙값 {s.median_return:+.2%} · 이익/손실 비 {payoff} · 평균 보유 {s.avg_hold_days:.0f}일',
          f'   익절 도달률 +7% {r1:.0%} · +13.5% {r2:.0%} · +20% {r3:.0%} · 2차 매수 {s.second_rate:.0%} · 재매수 {s.rebuy_rate:.0%}']
