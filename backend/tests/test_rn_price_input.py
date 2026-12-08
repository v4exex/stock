# ✏️ 가격 바꾸기 입력 검증: 숫자 해석 · 호가 내림 · 가격제한폭
from decimal import Decimal

import pytest

from rn_price_input import check_price_input, parse_number, price_limits

PREV = 31_000

@pytest.mark.parametrize('text, expected', [
  ('31200', Decimal(31200)), ('31,200', Decimal(31200)), (' 31200원 ', Decimal(31200)), ('31200.5', Decimal('31200.5')),
])
def test_parse_number_accepts_common_forms(text, expected):
  assert parse_number(text) == expected

@pytest.mark.parametrize('text', ['', 'abc', '-100', '3만', '31 200', '1e5', '.5'])
def test_parse_number_rejects_non_numbers(text):
  assert parse_number(text) is None

def test_non_number_asks_again():
  result = check_price_input('삼만', PREV)
  assert result.price is None and '숫자로' in result.error

def test_zero_is_rejected():
  assert '0보다 큰' in check_price_input('0', PREV).error

def test_price_on_tick_is_kept():
  assert check_price_input('31200', PREV) == (31_200, None, None)

def test_price_off_tick_is_floored_and_reports_original():
  result = check_price_input('31234', PREV)  # 2만~5만 구간 호가 50원
  assert (result.price, result.error, result.floored_from) == (31_200, None, Decimal(31234))

def test_limits_are_plus_minus_30_percent_on_tick():
  assert price_limits(31_000) == (21_700, 40_300)  # 21,700 · 40,300 = 호가 단위(50원)에 맞는 값

def test_limit_boundaries_inclusive_and_outside_rejected():
  assert check_price_input('21700', PREV).price == 21_700
  assert check_price_input('40300', PREV).price == 40_300
  for outside in ('21650', '40350'):
    result = check_price_input(outside, PREV)
    assert result.price is None and '21,700원 ~ 40,300원' in result.error

def test_price_above_or_below_zone_price_is_allowed():
  assert check_price_input('35000', PREV).price == 35_000 and check_price_input('25000', PREV).price == 25_000
