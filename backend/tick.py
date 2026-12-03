# 국내 주식 호가 단위 (2023년 이후 기준)
import math
from decimal import Decimal

# (이 가격 미만이면, 호가 단위)
TICK_TABLE = (
  (2_000, 1),
  (5_000, 5),
  (20_000, 10),
  (50_000, 50),
  (200_000, 100),
  (500_000, 500),
)
TOP_TICK = 1_000

def tick_size(price: Decimal | int) -> int:
  return next((tick for limit, tick in TICK_TABLE if price < limit), TOP_TICK)

def ceil_to_tick(price: Decimal | int) -> int:
  tick = tick_size(price)
  return math.ceil(Decimal(price) / tick) * tick

def floor_to_tick(price: Decimal | int) -> int:
  tick = tick_size(price)
  return math.floor(Decimal(price) / tick) * tick
