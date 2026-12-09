from decimal import Decimal

import pytest

from rn.tick import ceil_to_tick, floor_to_tick, tick_size

@pytest.mark.parametrize('price, tick', [
  (1_999, 1), (2_000, 5),
  (4_999, 5), (5_000, 10),
  (19_999, 10), (20_000, 50),
  (49_999, 50), (50_000, 100),
  (199_999, 100), (200_000, 500),
  (499_999, 500), (500_000, 1_000),
])
def test_tick_size_boundaries(price, tick):
  assert tick_size(price) == tick

def test_ceil_rounds_up_to_tick():
  assert ceil_to_tick(Decimal('48001')) == 48_050
  assert ceil_to_tick(Decimal('1440.2')) == 1_441

def test_floor_rounds_down_to_tick():
  assert floor_to_tick(Decimal('31249')) == 31_200
  assert floor_to_tick(Decimal('1040.9')) == 1_040

def test_value_on_tick_is_unchanged():
  assert ceil_to_tick(48_000) == 48_000
  assert floor_to_tick(31_200) == 31_200
