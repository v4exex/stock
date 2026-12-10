# 주문 계획 계산 (rn기법.md 9절). 금액 · 수량 · 가격 · 허용 기간만 계산하고 주문은 내지 않는다. 순수 함수
from datetime import date, timedelta
from typing import NamedTuple

from rn.config import FIRST_BUY_DENOMINATOR, FIRST_BUY_FIFTEENTHS, HOLD_DAYS_CHOICES, MAX_POSITIONS, SECOND_BUY_MULTIPLIER
from rn.price import second_buy_price

class OrderPlan(NamedTuple):
  price: int
  quantity: int            # 0이면 주문하지 않는다
  amount: int              # 실제 주문 금액 = 가격 × 수량
  skip_reason: str | None  # 건너뛰는 이유(한국어). 주문할 수 있으면 None
  reduced: bool = False    # 현금이 모자라 목표 금액보다 줄였는가

def first_buy_amount(capital: int) -> int:
  # 원금의 2/15. 정수 계산으로 원 단위 내림 (소수로 곱하면 오차가 생긴다)
  return capital * FIRST_BUY_FIFTEENTHS // FIRST_BUY_DENOMINATOR

def second_buy_amount(capital: int) -> int:
  # 2차 금액은 1차의 2배 (원금의 4/15)
  return first_buy_amount(capital) * SECOND_BUY_MULTIPLIER

def has_room(open_positions: int) -> bool:
  # 보유 + 미체결 종목 수가 MAX_POSITIONS(5) 미만이어야 새 1차 주문을 낼 수 있다
  return open_positions < MAX_POSITIONS

def plan_order(price: int, target_amount: int, cash: int | None = None) -> OrderPlan:
  # 금액 ÷ 가격을 내림. 주문 가능 현금이 모자라면 가능한 만큼 줄이고, 1주가 안 되면 건너뛴다
  amount = target_amount if cash is None else min(target_amount, cash)
  reduced = amount < target_amount
  quantity = amount // price if price > 0 else 0
  if quantity < 1:
    reason = f'주문 가능 금액 {amount:,}원이 1주 가격 {price:,}원보다 작아 건너뜁니다'
    return OrderPlan(price, 0, 0, reason, reduced)
  return OrderPlan(price, quantity, price * quantity, None, reduced)

def plan_first_order(capital: int, zone_price: int, open_positions: int, cash: int | None = None) -> OrderPlan:
  # 1차: zone_price에 원금의 2/15. 5종목이 차 있으면 새 1차 주문은 건너뛴다
  if not has_room(open_positions):
    return OrderPlan(zone_price, 0, 0, f'보유·미체결이 이미 {MAX_POSITIONS}종목이라 새 종목은 주문하지 않습니다')
  return plan_order(zone_price, first_buy_amount(capital), cash)

def plan_second_order(capital: int, zone_price: int, cash: int | None = None, price: int | None = None) -> OrderPlan:
  # 2차: 기본 가격은 원래 기준가 zone_price × 0.80(호가 내림), 금액은 원금의 4/15. 사용자가 가격을 바꿨으면 price로 받는다
  return plan_order(price or second_buy_price(zone_price), second_buy_amount(capital), cash)

def second_buy_price_options(zone_price: int, avg_fill_price: int | float) -> list[int]:
  # 2차 안내에 보여 줄 가격: ① 원래 선 기준(주문 기본값) ② 실제 1차 체결가 × 0.80. 같으면 하나만
  options = [second_buy_price(zone_price), second_buy_price(avg_fill_price)]
  return options[:1] if options[0] == options[1] else options

def second_buy_deadline(first_buy_date: date, hold_days: int) -> date:
  # 2차는 목표 보유기간의 절반 이내, 1차 매수일 기준 달력일 (60일이면 30일, 90일이면 45일)
  if hold_days not in HOLD_DAYS_CHOICES:
    raise ValueError(f'보유기간은 {HOLD_DAYS_CHOICES} 중 하나여야 합니다')
  return first_buy_date + timedelta(days=hold_days // 2)
