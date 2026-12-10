# 1차 체결 뒤 포지션 관리 (rn기법.md 9절, 백테스트용). 순수 함수
# 하루씩 일봉을 넘기며 2차 매수 · 3분할 익절 · 본절 · 만기 청산을 처리한다. 가정 A · B · C는 simulate_scenario
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple

from rn.config import BREAKEVEN_TRIGGER, HOLD_DAYS_DEFAULT, SECOND_BUY_MULTIPLIER, TAKE_PROFIT_STEPS
from rn.fill import Entry
from rn.price import second_buy_price
from rn.tick import ceil_to_tick

UNIT = 1_000_000          # 1차 금액(원). 수익률은 이 값과 무관하다. 포트폴리오 단계에서 원금 ÷ 9로 바뀐다
REBUY_UNITS = 1 + SECOND_BUY_MULTIPLIER   # C의 재매수: 1 · 2차 물량(3/9)을 한 번에

class Buy(NamedTuple):
  date: date
  price: int
  amount: int          # 원

class Exit(NamedTuple):
  date: date
  price: int
  qty: Fraction        # 팔린 주수 (금액 ÷ 가격이라 분수. 반올림을 피하려고 Fraction)
  reason: str          # '익절' · '본절' · '만기'

class Trade(NamedTuple):
  entry: Entry
  buys: tuple[Buy, ...]
  exits: tuple[Exit, ...]
  closed: bool         # 데이터 끝까지 다 못 팔았으면 False (승패에서 뺀다)

class _State(NamedTuple):
  qty: Fraction                           # 지금 들고 있는 주수
  cost: Fraction                          # 그 주수의 원가. 평단 = cost ÷ qty (남은 물량 기준)
  ladder: tuple[tuple[int, Fraction], ...]  # (익절 목표가, 수량)
  triggered: bool                         # 본절 발동 조건(+15% 고가)에 닿았는가
  second_done: bool
  sell_at_open: str | None                # 본절로 정하면 다음 날 시가에 판다
  buys: tuple[Buy, ...]
  exits: tuple[Exit, ...]

class _Rules(NamedTuple):
  steps: tuple[Decimal, ...]
  breakeven_trigger: Decimal | None
  unit: int
  last_day: date                 # 이 날짜가 지난 첫 거래일에 만기 청산
  second_last_day: date | None   # 이 날짜까지 2차 매수 가능. None이면 2차를 쓰지 않는다
  second_price: int
  bad_news_day: date | None = None   # 이 날짜 다음 거래일 시가에 악재로 정리. None이면 쓰지 않는다

def target_price(avg: Decimal | int, step: Decimal) -> int:
  # 익절 목표가: 평단 × (1 + step), 호가 올림 (매도 지정가가 목표보다 낮아지지 않게)
  return ceil_to_tick(Decimal(avg) * (1 + step))

def expiry_date(entry_date: date, hold_days: int) -> date:
  return entry_date + timedelta(days=hold_days)

def _avg(qty: Fraction, cost: Fraction) -> Decimal:
  avg = cost / qty
  return Decimal(avg.numerator) / Decimal(avg.denominator)

def _ladder(qty: Fraction, cost: Fraction, steps: tuple[Decimal, ...]) -> tuple[tuple[int, Fraction], ...]:
  # 남은 물량을 같은 수량으로 나눠 평단 기준 목표가마다 건다
  avg = _avg(qty, cost)
  return tuple((target_price(avg, s), qty / len(steps)) for s in steps)

def _open_state(entry: Entry, rules: _Rules, units: int) -> _State:
  amount = units * rules.unit
  qty = Fraction(amount, entry.price)
  buys = (Buy(entry.date, entry.price, amount),)
  return _State(qty, Fraction(amount), _ladder(qty, Fraction(amount), rules.steps), False, False, None, buys, ())

def _sell(state: _State, day: date, price: int, qty: Fraction, reason: str) -> _State:
  cost_out = state.cost * qty / state.qty
  return state._replace(qty=state.qty - qty, cost=state.cost - cost_out, exits=state.exits + (Exit(day, price, qty, reason),))

def _second_buy(state: _State, row: dict, rules: _Rules) -> _State:
  # 허용 기간 안에서 저가가 2차 가격에 닿으면 1차의 2배 금액을 산다 (시가가 이미 아래면 시가). 본절 조건을 지난 뒤에는 사지 않는다
  day = row['stck_bsop_date']
  due = rules.second_last_day is not None and day <= rules.second_last_day
  if not due or state.second_done or state.triggered or row['stck_lwpr'] > rules.second_price:
    return state
  price = min(row['stck_oprc'], rules.second_price)
  amount = SECOND_BUY_MULTIPLIER * rules.unit
  qty, cost = state.qty + Fraction(amount, price), state.cost + amount
  return state._replace(qty=qty, cost=cost, ladder=_ladder(qty, cost, rules.steps), triggered=False, second_done=True,
                        buys=state.buys + (Buy(day, price, amount),))

def _take_profits(state: _State, row: dict) -> _State:
  # 고가가 닿은 목표를 판다. 시가가 이미 목표 위면 시가에 판다 (지정가 매도의 일반 동작)
  day = row['stck_bsop_date']
  hit = [(price, qty) for price, qty in state.ladder if row['stck_hgpr'] >= price]
  for price, qty in hit:
    state = _sell(state, day, max(row['stck_oprc'], price), qty, '익절')
  return state._replace(ladder=tuple(t for t in state.ladder if t not in hit))

def _check_breakeven(state: _State, row: dict, rules: _Rules) -> _State:
  # 평단 × (1 + 발동 비율)에 고가가 닿은 뒤 종가가 평단 이하면 다음 날 시가에 정리하기로 한다
  if rules.breakeven_trigger is None:
    return state
  avg = _avg(state.qty, state.cost)
  triggered = state.triggered or row['stck_hgpr'] >= avg * (1 + rules.breakeven_trigger)
  if triggered and row['stck_clpr'] <= avg:
    return state._replace(triggered=True, sell_at_open='본절')
  return state._replace(triggered=triggered)

def _forced_reason(rules: _Rules, day: date) -> str | None:
  # 그날 시가에 무조건 파는 이유: 악재 공시 다음 거래일 · 만기
  if rules.bad_news_day is not None and day > rules.bad_news_day:
    return '악재'
  return '만기' if day > rules.last_day else None

def _step_day(state: _State, row: dict, rules: _Rules) -> tuple[_State, bool]:
  # 하루치. (새 상태, 포지션이 끝났는가). 체결일(2차는 매수한 날)에는 익절 · 본절을 보지 않는다
  day = row['stck_bsop_date']
  reason = state.sell_at_open or _forced_reason(rules, day)
  if reason:
    return _sell(state, day, row['stck_oprc'], state.qty, reason), True
  bought = _second_buy(state, row, rules)
  if bought is not state:
    return bought, False
  state = _take_profits(state, row)
  if state.qty == 0:
    return state, True
  return _check_breakeven(state, row, rules), False

def _rules(entry: Entry, hold_days: int, steps, breakeven_trigger, second_buy: bool, unit: int, bad_news_day: date | None = None) -> _Rules:
  second_last = entry.date + timedelta(days=hold_days // 2) if second_buy else None
  return _Rules(steps, breakeven_trigger, unit, expiry_date(entry.date, hold_days), second_last, second_buy_price(entry.zone_price), bad_news_day)

def simulate_position(entry: Entry, rows: list[dict], hold_days: int = HOLD_DAYS_DEFAULT, steps: tuple[Decimal, ...] = TAKE_PROFIT_STEPS,
                      breakeven_trigger: Decimal | None = None, second_buy: bool = False, unit: int = UNIT, first_units: int = 1,
                      bad_news_day: date | None = None) -> Trade:
  # 체결 다음 날부터 일봉을 순서대로 본다 (같은 날 매수와 익절이 겹치면 익절은 다음 날부터, 9절)
  # breakeven_trigger가 None이면 본절 정리를 하지 않는다. second_buy가 True면 2차 허용 기간(보유일의 절반) 안에 2차를 산다
  # bad_news_day를 주면 그 날짜 다음 거래일 시가에 전량 정리한다 (악재 공시가 보유 중에 나온 경우)
  rules = _rules(entry, hold_days, steps, breakeven_trigger, second_buy, unit, bad_news_day)
  state = _open_state(entry, rules, first_units)
  for row in (r for r in rows if r['stck_bsop_date'] > entry.date):
    state, done = _step_day(state, row, rules)
    if done:
      return Trade(entry, state.buys, state.exits, True)
  return Trade(entry, state.buys, state.exits, False)

def _rebuy_entry(first: Trade, rows: list[dict], hold_days: int) -> Entry | None:
  # C: 본절로 끝난 뒤, 2차 허용 기간 안에 zone × 0.8에 닿으면 그날 다시 산다 (시가가 이미 아래면 시가)
  entry = first.entry
  price_line = second_buy_price(entry.zone_price)
  last_day = entry.date + timedelta(days=hold_days // 2)
  after = first.exits[-1].date
  hit = next((r for r in rows if after < r['stck_bsop_date'] <= last_day and r['stck_lwpr'] <= price_line), None)
  if hit is None:
    return None
  return entry._replace(date=hit['stck_bsop_date'], price=min(hit['stck_oprc'], price_line))

def simulate_scenario(entry: Entry, rows: list[dict], mode: str, hold_days: int = HOLD_DAYS_DEFAULT,
                      steps: tuple[Decimal, ...] = TAKE_PROFIT_STEPS, unit: int = UNIT) -> tuple[Trade, ...]:
  # 9절의 가정. A: 본절 없이 2차까지 기다려 만기까지 보유 · B: +15% 뒤 본절에서 정리 · C: B + 본절 뒤 zone×0.8에서 3/9를 한 번에 재매수
  # 재매수 포지션은 새 매수일부터 hold_days를 다시 세고 새 평단 기준으로 익절한다. 본절과 2차는 다시 쓰지 않는다 `[제안]`
  trigger = None if mode == 'A' else BREAKEVEN_TRIGGER
  first = simulate_position(entry, rows, hold_days, steps, trigger, True, unit)
  if mode != 'C' or not first.closed or first.exits[-1].reason != '본절':
    return (first,)
  rebuy = _rebuy_entry(first, rows, hold_days)
  if rebuy is None:
    return (first,)
  return (first, simulate_position(rebuy, rows, hold_days, steps, None, False, unit, REBUY_UNITS))

def _proceeds(trades: tuple[Trade, ...], sell_cost: float) -> float:
  return sum(float(e.qty) * e.price * (1 - sell_cost) for t in trades for e in t.exits)

def _invested(trades: tuple[Trade, ...], buy_cost: float) -> float:
  return sum(b.amount * (1 + buy_cost) for t in trades for b in t.buys)

def scenario_invested(trades: tuple[Trade, ...], buy_cost: float = 0.0) -> float:
  # 한 신호에서 나온 거래의 총 투입 금액(원). 비용률을 주면 매수 수수료를 더한다
  return _invested(trades, buy_cost)

def scenario_pnl(trades: tuple[Trade, ...], buy_cost: float = 0.0, sell_cost: float = 0.0) -> float | None:
  # 한 신호에서 나온 거래의 손익(원). 비용률을 주면 수수료 · 세금을 뺀다. 청산이 끝나지 않았으면 None
  if not all(t.closed for t in trades):
    return None
  return _proceeds(trades, sell_cost) - _invested(trades, buy_cost)

def scenario_end(trades: tuple[Trade, ...]) -> date | None:
  # 마지막 청산일. 끝나지 않았으면 None (데이터 끝까지 슬롯을 차지한다)
  if not all(t.closed for t in trades):
    return None
  return max(e.date for t in trades for e in t.exits)

def gross_return(trade: Trade) -> float | None:
  # 수수료 · 세금 전 수익률 (투입 금액 기준). 청산이 끝나지 않았으면 None
  return scenario_return((trade,))

def scenario_return(trades: tuple[Trade, ...], buy_cost: float = 0.0, sell_cost: float = 0.0) -> float | None:
  # 한 신호에서 나온 거래를 합친 수익률 (C는 본절 거래 + 재매수 거래). 하나라도 청산이 끝나지 않았으면 None
  if not all(t.closed for t in trades):
    return None
  return _proceeds(trades, sell_cost) / _invested(trades, buy_cost) - 1
