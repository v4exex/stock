# 2차 3분할(-17 · -20 · -23%)의 가격과 수량
import pytest

from rn.price import second_buy_price
from rn.second_split import plan_second_split, split_price, split_quantity

ZONE = 10_400   # 2차 가격 8,630 / 8,320 / 8,000

def quantities(total: int) -> dict[int, int]:
  # -20% 가격으로 딱 total주를 살 수 있는 1차 체결금액을 넣는다 (2차 금액은 그 2배)
  return {o.drop_pct: o.quantity for o in plan_second_split(ZONE, 8_320 * total // 2)}

def test_prices_are_floored_to_tick():
  assert [split_price(ZONE, pct) for pct in (17, 20, 23)] == [8_630, 8_320, 8_000]

@pytest.mark.parametrize('zone', [1_040, 7_800, 31_200, 208_000, 1_040_000])
def test_middle_price_equals_backtest_second_price(zone):
  assert split_price(zone, 20) == second_buy_price(zone)

@pytest.mark.parametrize('total, parts', [(1, [1, 0, 0]), (2, [1, 1, 0]), (5, [2, 2, 1]), (9, [3, 3, 3])])
def test_shares_split_evenly_with_remainder_first(total, parts):
  assert split_quantity(total, 3) == parts

@pytest.mark.parametrize('total, expected', [
  (1, {20: 1}), (2, {17: 1, 20: 1}), (5, {17: 2, 20: 2, 23: 1}), (9, {17: 3, 20: 3, 23: 3}),
])
def test_remainder_goes_to_20_then_17(total, expected):
  assert quantities(total) == expected

def test_orders_are_sorted_from_high_price():
  orders = plan_second_split(ZONE, 8_320 * 5)
  assert [o.price for o in orders] == [8_630, 8_320, 8_000]

def test_one_expensive_share_still_gets_second_buy():
  # 1차 1주(104,000원)면 2차 총 2주: 금액을 셋으로 나눴다면 모두 0주가 됐을 경우
  orders = plan_second_split(104_000, 104_000)
  assert [(o.drop_pct, o.quantity) for o in orders] == [(17, 1), (20, 1)]

def test_amount_exceeds_budget_only_slightly():
  # 넘는 폭은 -20% 가격 1주의 5% 안
  for filled in range(50_000, 2_000_000, 7_919):
    spent = sum(o.price * o.quantity for o in plan_second_split(ZONE, filled))
    assert spent <= filled * 2 + second_buy_price(ZONE) * 0.05

def test_too_small_fill_makes_no_order():
  assert plan_second_split(ZONE, 1_000) == []
