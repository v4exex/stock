# ✏️ 가격 바꾸기: 사용자가 보낸 글자를 주문 가격으로 바꾸고 검증한다 (rn기법.md 12절). 순수 함수
# 입력값은 호가 단위로 내리고, 숫자가 아니거나 0 이하이거나 가격제한폭(전일 종가 ±30%) 밖이면 오류 메시지를 돌려준다
import re
from decimal import Decimal
from typing import NamedTuple

from rn.config import PRICE_LIMIT_PCT
from rn.tick import ceil_to_tick, floor_to_tick

class PriceInput(NamedTuple):
  price: int | None            # 호가 단위로 내린 가격. 오류면 None
  error: str | None            # 사용자에게 보여 줄 한국어 오류. 정상이면 None
  floored_from: Decimal | None = None  # 호가 단위로 내려서 값이 바뀌었으면 입력한 값

def parse_number(text: str) -> Decimal | None:
  # '31,200' · '31200원' · '31200.5'를 숫자로. 숫자가 아니면 None
  cleaned = text.strip().replace(',', '').removesuffix('원').strip()
  return Decimal(cleaned) if re.fullmatch(r'\d+(\.\d+)?', cleaned) else None

def price_limits(prev_close: int) -> tuple[int, int]:
  # 가격제한폭 안의 (하한, 상한). 호가 단위에 맞춰 하한은 올림, 상한은 내림
  return (ceil_to_tick(prev_close * (1 - PRICE_LIMIT_PCT)), floor_to_tick(prev_close * (1 + PRICE_LIMIT_PCT)))

def check_price_input(text: str, prev_close: int) -> PriceInput:
  value = parse_number(text)
  if value is None:
    return PriceInput(None, '숫자로 입력해 주세요 (예: 31200)')
  price = floor_to_tick(value)
  if price <= 0:
    return PriceInput(None, '0보다 큰 가격을 입력해 주세요')
  lower, upper = price_limits(prev_close)
  if not lower <= price <= upper:
    return PriceInput(None, f'가격제한폭(전일 종가 ±30%)을 벗어났습니다. {lower:,}원 ~ {upper:,}원 사이로 입력해 주세요')
  return PriceInput(price, None, value if value != price else None)
