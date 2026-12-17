# 실전 2차 매수 3분할 계산: -17 · -20 · -23% 예약의 가격과 수량 (rn기법.md 9절). 순수 함수: 주문은 내지 않는다
# 금액이 아니라 주수를 나눈다. 금액을 셋으로 나누면 비싼 주식은 세 건 모두 1주가 안 되기 때문이다
from decimal import Decimal
from typing import NamedTuple

from rn.config import SECOND_BUY_MULTIPLIER, SECOND_SPLIT_DROP_PCTS
from rn.price import second_buy_price
from rn.tick import floor_to_tick

class SplitOrder(NamedTuple):
  drop_pct: int   # rn_second_orders.drop_pct
  price: int
  quantity: int

def split_price(base_price: int, drop_pct: int) -> int:
  # 기준가(1차 평균 체결가)에서 drop_pct%만큼 내린 값, 호가 내림
  return floor_to_tick(Decimal(base_price) * (100 - drop_pct) / 100)

def split_quantity(total: int, parts: int) -> list[int]:
  # 똑같이 나누고 남는 주는 앞에서부터 한 주씩 (5주를 3으로: 2 · 2 · 1)
  base, extra = divmod(total, parts)
  return [base + (i < extra) for i in range(parts)]

def second_total_quantity(base_price: int, first_filled_amount: int) -> int:
  # 2차 총 주수 = 실제 1차 체결금액 × 2 ÷ (-20% 가격), 내림
  return first_filled_amount * SECOND_BUY_MULTIPLIER // second_buy_price(base_price)

def plan_second_split(base_price: int, first_filled_amount: int) -> list[SplitOrder]:
  # base_price = 1차 평균 체결가. 높은 가격부터 돌려준다. 0주인 가격은 뺀다. 나머지가 있으면 합계가 2차 금액을 조금 넘을 수 있다 (사용자가 괜찮다고 정함)
  quantities = split_quantity(second_total_quantity(base_price, first_filled_amount), len(SECOND_SPLIT_DROP_PCTS))
  orders = [SplitOrder(pct, split_price(base_price, pct), qty) for pct, qty in zip(SECOND_SPLIT_DROP_PCTS, quantities) if qty > 0]
  return sorted(orders, key=lambda o: o.drop_pct)
