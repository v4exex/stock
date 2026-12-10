# 9절 비중 · 수량 · 2차 규칙 (원금 1,500만 원 예시: 1차 200만 = 2/15, 2차 400만)
from datetime import date

import pytest

from rn.order_plan import (first_buy_amount, has_room, plan_first_order, plan_order, plan_second_order,
                           second_buy_amount, second_buy_deadline, second_buy_price_options)
from rn.price import second_buy_price

CAPITAL = 15_000_000

def test_amounts_follow_two_fifteenths_and_double():
  assert first_buy_amount(CAPITAL) == 2_000_000
  assert second_buy_amount(CAPITAL) == 4_000_000

def test_first_amount_floors_to_won():
  assert first_buy_amount(1_000_000) == 133_333

def test_quantity_floors():
  plan = plan_order(31_200, 1_000_000)
  assert (plan.quantity, plan.amount, plan.skip_reason, plan.reduced) == (32, 998_400, None, False)

def test_cash_shortage_reduces_order():
  plan = plan_order(31_200, 1_000_000, cash=500_000)
  assert (plan.quantity, plan.reduced) == (16, True)

def test_less_than_one_share_is_skipped_with_reason():
  plan = plan_order(2_000_000, 1_000_000)
  assert plan.quantity == 0 and plan.amount == 0 and '1주 가격' in plan.skip_reason

def test_zero_cash_is_skipped():
  assert plan_order(31_200, 1_000_000, cash=0).quantity == 0

def test_max_five_positions_blocks_new_first_order():
  assert has_room(4) and not has_room(5)
  plan = plan_first_order(CAPITAL, 31_200, open_positions=5)
  assert plan.quantity == 0 and '5종목' in plan.skip_reason

def test_first_order_uses_zone_price():
  plan = plan_first_order(CAPITAL, 31_200, open_positions=0)
  assert (plan.price, plan.quantity) == (31_200, 64)

def test_second_order_price_is_zone_times_080_and_double_amount():
  plan = plan_second_order(CAPITAL, 31_200)
  assert plan.price == second_buy_price(31_200)
  assert plan.quantity == 4_000_000 // plan.price

def test_second_order_uses_user_price_when_given_but_same_amount():
  plan = plan_second_order(CAPITAL, 31_200, price=20_000)
  assert (plan.price, plan.quantity) == (20_000, 200)

def test_second_price_options_merge_when_fill_equals_zone():
  assert len(second_buy_price_options(31_200, 31_200)) == 1
  options = second_buy_price_options(31_200, 30_000)
  assert options == [second_buy_price(31_200), second_buy_price(30_000)] and options[0] != options[1]

@pytest.mark.parametrize('hold, days', [(60, 30), (90, 45)])
def test_second_deadline_is_half_of_hold_days(hold, days):
  assert (second_buy_deadline(date(2026, 12, 8), hold) - date(2026, 12, 8)).days == days

def test_deadline_rejects_other_hold_days():
  with pytest.raises(ValueError):
    second_buy_deadline(date(2026, 12, 8), 75)

def test_first_amount_has_no_float_error_for_round_capitals():
  for multiple in range(1, 200):
    assert first_buy_amount(15 * multiple * 100_000) == 2 * multiple * 100_000
