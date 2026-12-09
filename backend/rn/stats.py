# 백테스트 집계 (rn기법.md 9절 출력 양식). 순수 함수
from datetime import date
from statistics import mean, median
from typing import NamedTuple

from rn.config import BUY_COST_RATE, SELL_COST_RATE
from rn.portfolio import Accepted
from rn.position import scenario_invested, scenario_pnl, scenario_return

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
  weighted_return: float | None = None   # 전체 손익 ÷ 전체 투입 금액 (거래마다 금액이 달라 평균과 다르다)
  total_pnl: float = 0.0                 # 청산된 거래의 손익 합 (원)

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
  invested = sum(scenario_invested(a.trades, buy_cost) for a in done)
  pnl = sum(scenario_pnl(a.trades, buy_cost, sell_cost) for a in done)
  return Stats(n, len(accepted) - n, _rate(len(wins), n), mean(returns), median(returns), payoff,
               mean(_hold_days(a) for a in done), tuple(_rate(sum(1 for p in profit_exits if p >= k), n) for k in (1, 2, 3)),
               _rate(sum(1 for a in done if len(a.trades[0].buys) > 1), n), _rate(sum(1 for a in done if len(a.trades) > 1), n), n < MIN_SAMPLE, pnl / invested, pnl)

def stats_lines(label: str, s: Stats) -> list[str]:
  # 사람이 읽는 출력. 표본이 적으면 결론을 내지 않는다고 적는다
  if s.closed == 0:
    return [f'{label}: 청산된 거래 없음 (미청산 {s.open}건)']
  note = ' ※표본 부족, 결론 보류' if s.small else ''
  payoff = f'{s.payoff:.2f}' if s.payoff is not None else '-'
  r1, r2, r3 = s.reach
  return [f'{label}: 청산 {s.closed}건 · 미청산 {s.open}건{note}',
          f'   승률 {s.win_rate:.1%} · 평균 {s.mean_return:+.2%} · 중앙값 {s.median_return:+.2%} · 이익/손실 비 {payoff} · 평균 보유 {s.avg_hold_days:.0f}일',
          f'   투입 가중 수익률 {s.weighted_return:+.2%} · 손익 합 {s.total_pnl:+,.0f}원',
          f'   익절 도달률 +7% {r1:.0%} · +13.5% {r2:.0%} · +20% {r3:.0%} · 2차 매수 {s.second_rate:.0%} · 재매수 {s.rebuy_rate:.0%}']

def has_second_buy(a: Accepted) -> bool:
  return len(a.trades[0].buys) > 1

def split_by_second(accepted: tuple[Accepted, ...]) -> tuple[tuple[Accepted, ...], tuple[Accepted, ...]]:
  # (1차만 산 신호, 2차까지 간 신호). 2차까지 간 쪽은 투입이 3배라 손익에 미치는 무게가 다르다
  return tuple(a for a in accepted if not has_second_buy(a)), tuple(a for a in accepted if has_second_buy(a))

def second_split_lines(accepted: tuple[Accepted, ...], buy_cost: float = float(BUY_COST_RATE), sell_cost: float = float(SELL_COST_RATE)) -> list[str]:
  # 1차만 / 2차까지로 나눈 집계. 둘째 줄부터 들여쓴다
  lines = []
  for label, group in zip(('└ 1차만', '└ 2차까지'), split_by_second(accepted)):
    if group:
      head, *rest = stats_lines(label, trade_stats(group, buy_cost, sell_cost))
      lines += ['   ' + head] + ['      ' + line.strip() for line in rest]
  return lines

def slot_utilization(accepted: tuple[Accepted, ...], first_day: date, last_day: date, slots: int) -> float:
  # 슬롯이 차 있던 날 수 ÷ (슬롯 수 × 전체 기간). 청산되지 않은 신호는 마지막 날까지 차 있다고 본다
  span = max((last_day - first_day).days, 1)
  used = sum(((a.end or last_day) - a.trades[0].entry.date).days for a in accepted)
  return used / (slots * span)
