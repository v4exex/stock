# 자본 배분 시뮬레이션 (rn기법.md 15-2절, 백테스트용). 순수 함수
# 슬롯 수 · 1차 금액 · 투입 한도(원금 배수)를 정해 놓고 날짜를 하루씩 넘기며 신호를 받는다
# 투입 한도는 투입 원가(1 · 2차로 들어간 금액 중 아직 들고 있는 몫)로 센다. 한도에 걸리면 신규 신호는 건너뛰고 2차는 생략한다(1차만 보유)
# 같은 날에는 기존 종목의 2차를 먼저 처리하고 신규 진입을 본다. 한도가 원금보다 크면 넘는 몫을 융자로 보고 이자 · 반대매매를 rn_credit이 계산한다
from bisect import bisect_left
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Callable, NamedTuple

from rn.config import TAKE_PROFIT_STEPS
from backtest.capital.credit import Credit, equity_curve, liquidate
from backtest.capital.curve import COSTS, holding_of
from rn.equity import Drawdown, Series, max_drawdown
from rn.portfolio import Candidate, sort_key
from rn.position import Trade, simulate_position

BASE_FIFTEENTHS = 15   # 원금/15이 기본 1차 금액: 5종목 x (1차 + 2차 2배 = 3단위)

class Plan(NamedTuple):
  own: int                       # 원금
  unit: int                      # 1차 금액
  slots: int                     # 동시 보유 종목 수
  cap: float | None = None       # 투입 원가 한도(원금 배수). None이면 제한 없음
  credit: Credit = Credit()
  hold_days: int = 60
  steps: tuple[Decimal, ...] = TAKE_PROFIT_STEPS
  breakeven: Decimal | None = None   # 기본은 가정 A(본절 없음, 사용자 결정 2026-12-10). 가정 B는 BREAKEVEN_TRIGGER를 넘긴다

def unit_of(own: int, fifteenths: float) -> int:
  # 1차 금액 = 원금의 (fifteenths / 15). 정수 나눗셈
  return int(own // BASE_FIFTEENTHS * fifteenths)

# ── 거래 기록과 투입 원가 시점표
class TradeInfo(NamedTuple):
  trade: Trade
  timeline: tuple[list[date], list[float]]   # 매수 · 매도가 일어난 날과 그 직후 투입 원가

def cost_timeline(trade: Trade) -> tuple[list[date], list[float]]:
  events = sorted([(b.date, 0, b.amount, b.amount / b.price) for b in trade.buys] + [(e.date, 1, 0, float(e.qty)) for e in trade.exits])
  cost = qty = 0.0
  dates, costs = [], []
  for day, kind, amount, shares in events:
    if kind == 0:
      cost, qty = cost + amount, qty + shares
    else:
      cost, qty = cost - cost * shares / qty, qty - shares
    dates.append(day)
    costs.append(cost)
  return dates, costs

def cost_before(timeline: tuple[list[date], list[float]], day: date) -> float:
  # day 이전(당일 제외)까지의 투입 원가
  i = bisect_left(timeline[0], day)
  return timeline[1][i - 1] if i else 0.0

def trade_book(plan: Plan, bad_day_of: Callable[[Candidate], date | None] = lambda cand: None) -> Callable[[Candidate, bool], TradeInfo]:
  # bad_day_of: 후보마다 보유 중 처음 나온 악재 공시 날짜(없으면 None). 있으면 다음 거래일 시가에 정리한다
  # 신호 하나를 2차 있음/없음으로 시뮬레이션한 결과를 기억해 둔다. 같은 Plan의 여러 실행(시드 · 기간)이 같은 책을 쓴다
  cache: dict[tuple, TradeInfo] = {}
  def trade_of(cand: Candidate, second: bool) -> TradeInfo:
    key = (cand.code, cand.entry.date, second)
    if key not in cache:
      trade = simulate_position(cand.entry, cand.rows, plan.hold_days, plan.steps, plan.breakeven, second, plan.unit, 1, bad_day_of(cand))
      cache[key] = TradeInfo(trade, cost_timeline(trade))
    return cache[key]
  return trade_of

# ── 슬롯
class Slot(NamedTuple):
  cand: Candidate
  second: bool       # 2차를 쓰는가 (한도에 걸리면 꺼진다)
  info: TradeInfo

def _end(slot: Slot) -> date | None:
  trade = slot.info.trade
  return max(e.date for e in trade.exits) if trade.closed and trade.exits else None

def _alive(slot: Slot, day: date) -> bool:
  end = _end(slot)
  return end is None or end >= day

def _second_amount_today(slot: Slot, day: date) -> int | None:
  buys = slot.info.trade.buys
  return buys[1].amount if slot.second and len(buys) > 1 and buys[1].date == day else None

def _fits(limit: float | None, used: float, amount: float) -> bool:
  return limit is None or used + amount <= limit

def _settle_seconds(slots: list[Slot], live: list[int], day: date, used: float, limit: float | None,
                    trade_of: Callable[[Candidate, bool], TradeInfo]) -> tuple[float, dict[int, Slot]]:
  # 오늘 2차를 사야 하는 종목: 한도 안이면 받고, 넘으면 2차를 끈 슬롯(1차만 보유)으로 바꾼다. (투입 합계, 바뀐 슬롯)
  changes: dict[int, Slot] = {}
  for i in live:
    amount = _second_amount_today(slots[i], day)
    if amount is None:
      continue
    if _fits(limit, used, amount):
      used += amount
    else:
      changes[i] = Slot(slots[i].cand, False, trade_of(slots[i].cand, False))
  return used, changes

def _verdict(plan: Plan, cand: Candidate, slots: list[Slot], live: list[int], used: float, limit: float | None) -> str:
  # 신규 신호: 'skip'(보유 중 · 슬롯 가득 · 1주 미만) · 'cap'(투입 한도) · 'take'
  if any(slots[i].cand.code == cand.code for i in live) or len(live) >= plan.slots or plan.unit < cand.entry.price:
    return 'skip'
  return 'take' if _fits(limit, used, plan.unit) else 'cap'

def _group_by_date(ordered: list[Candidate]) -> dict[date, list[Candidate]]:
  by_date: dict[date, list[Candidate]] = defaultdict(list)
  for c in ordered:
    by_date[c.entry.date].append(c)
  return by_date

class Run(NamedTuple):
  slots: list[Slot]
  skipped_cap: int       # 투입 한도 때문에 건너뛴 신규 신호
  skipped_second: int    # 투입 한도 때문에 생략한 2차

def simulate(plan: Plan, candidates: list[Candidate], days: list[date], trade_of: Callable[[Candidate, bool], TradeInfo],
             priority: str = 'elapsed', seed: int = 0) -> Run:
  by_date = _group_by_date(sorted(candidates, key=sort_key(priority, seed)))
  limit = None if plan.cap is None else plan.cap * plan.own
  slots: list[Slot] = []
  live: list[int] = []
  skipped_cap = skipped_second = 0
  for day in days:
    live = [i for i in live if _alive(slots[i], day)]
    used = sum(cost_before(slots[i].info.timeline, day) for i in live)
    used, changes = _settle_seconds(slots, live, day, used, limit, trade_of)
    for i, slot in changes.items():
      slots[i] = slot
    skipped_second += len(changes)
    for cand in by_date.get(day, []):
      verdict = _verdict(plan, cand, slots, live, used, limit)
      if verdict == 'cap':
        skipped_cap += 1
      elif verdict == 'take':
        slots.append(Slot(cand, True, trade_of(cand, True)))
        live.append(len(slots) - 1)
        used += plan.unit
  return Run(slots, skipped_cap, skipped_second)

# ── 평가
class Result(NamedTuple):
  annual_return: float     # 원금 대비 단순 연환산 수익률 (융자 이자 반영)
  drawdown: Drawdown       # 자기 자산 곡선의 최대 낙폭
  max_loan: float          # 최대 융자 (원금 배수)
  invested: float          # 평균 투입률 (투입 원가 ÷ 원금의 날짜 평균)
  trades: int
  skipped_cap: int
  skipped_second: int
  liquidations: int        # 반대매매로 판 종목 수
  equity: list[float]      # days와 같은 길이의 자기 자산 곡선

def evaluate(plan: Plan, candidates: list[Candidate], days: list[date], years: float, series: dict[str, Series],
             trade_of: Callable[[Candidate, bool], TradeInfo], priority: str = 'elapsed', seed: int = 0,
             costs: tuple[float, float] = COSTS) -> Result:
  run = simulate(plan, candidates, days, trade_of, priority, seed)
  holdings = [holding_of(s.cand.code, s.cand.rows, series[s.cand.code], s.info.trade) for s in run.slots]
  done = liquidate(plan.own, holdings, days, plan.credit, costs)
  equity, max_loan = equity_curve(plan.own, done.pnl, done.mv, days, plan.credit.rate)
  invested = sum(sum(c.cost) for c in done.curves) / len(days) / plan.own
  return Result((equity[-1] - plan.own) / plan.own / years, max_drawdown(days, equity), max_loan / plan.own, invested,
                len(run.slots), run.skipped_cap, run.skipped_second, done.events, equity)
