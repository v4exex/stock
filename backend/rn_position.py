# 1차 체결 뒤 포지션 관리 (rn기법.md 9절, 백테스트용). 순수 함수
# 이 버전은 1차만 보유하는 단순형: 2차 매수 없이 3분할 익절 · 본절 · 만기 청산만 한다
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple

from rn_config import HOLD_DAYS_DEFAULT, TAKE_PROFIT_STEPS
from rn_fill import Entry
from tick import ceil_to_tick

class Exit(NamedTuple):
  date: date
  price: int
  fraction: Fraction   # 포지션 중 이 만큼을 팔았다
  reason: str          # '익절' · '본절' · '만기'

class Trade(NamedTuple):
  entry: Entry
  exits: tuple[Exit, ...]
  closed: bool         # 데이터 끝까지 다 못 팔았으면 False (승패에서 뺀다)

def target_price(entry_price: int, step: Decimal) -> int:
  # 익절 목표가: 평단 × (1 + step), 호가 올림 (매도 지정가가 목표보다 낮아지지 않게)
  return ceil_to_tick(Decimal(entry_price) * (1 + step))

def expiry_date(entry_date: date, hold_days: int) -> date:
  return entry_date + timedelta(days=hold_days)

def _take_profits(row: dict, targets: list[tuple[int, Fraction]], day: date) -> tuple[list[Exit], list[tuple[int, Fraction]]]:
  # 그날 고가가 닿은 목표를 판다. 시가가 이미 목표 위면 시가에 판다 (지정가 매도의 일반 동작). (체결, 남은 목표)
  hit = [(price, fraction) for price, fraction in targets if row['stck_hgpr'] >= price]
  rest = [t for t in targets if t not in hit]
  return [Exit(day, max(row['stck_oprc'], price), fraction, '익절') for price, fraction in hit], rest

def _sold(exits: list[Exit]) -> Fraction:
  return sum((e.fraction for e in exits), Fraction(0))

def simulate_position(entry: Entry, rows: list[dict], hold_days: int = HOLD_DAYS_DEFAULT,
                      steps: tuple[Decimal, ...] = TAKE_PROFIT_STEPS, breakeven_trigger: Decimal | None = None) -> Trade:
  # 체결 다음 날부터 일봉을 순서대로 본다 (같은 날 매수와 익절이 겹치면 익절은 다음 날부터, 9절)
  # breakeven_trigger가 None이면 본절 정리를 하지 않는다 (가정 A). 값이 있으면 가정 B: 그만큼 오른 뒤 종가가 평단 이하면 다음 날 시가에 정리
  targets = [(target_price(entry.price, s), Fraction(1, len(steps))) for s in steps]
  trigger_price = None if breakeven_trigger is None else Decimal(entry.price) * (1 + breakeven_trigger)
  last_day = expiry_date(entry.date, hold_days)
  exits: list[Exit] = []
  triggered = False
  sell_at_open: str | None = None

  for row in (r for r in rows if r['stck_bsop_date'] > entry.date):
    day = row['stck_bsop_date']
    reason = sell_at_open or ('만기' if day > last_day else None)
    if reason:
      exits.append(Exit(day, row['stck_oprc'], 1 - _sold(exits), reason))
      return Trade(entry, tuple(exits), True)
    done, targets = _take_profits(row, targets, day)
    exits += done
    if not targets:
      return Trade(entry, tuple(exits), True)
    triggered = triggered or (trigger_price is not None and row['stck_hgpr'] >= trigger_price)
    if triggered and row['stck_clpr'] <= entry.price:
      sell_at_open = '본절'
  return Trade(entry, tuple(exits), False)

def gross_return(trade: Trade) -> float | None:
  # 수수료 · 세금 전 수익률 (매수가 기준 가중 평균). 청산이 끝나지 않았으면 None
  if not trade.closed:
    return None
  return sum(float(e.fraction) * (e.price / trade.entry.price - 1) for e in trade.exits)
