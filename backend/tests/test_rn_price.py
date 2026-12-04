# rn기법.md 4절 가격표 (테스트 정답지)와 14절 1~4번
import pytest

from rn_price import arm_price, line_pairs, rn_lines, second_buy_price, zone_price

# (U, arm, L, zone, 2차 강의값)
PRICE_TABLE = [
  (1_500, 1_440, 1_000, 1_040, 830),
  (2_000, 1_920, 1_500, 1_560, 1_250),
  (3_000, 2_880, 2_000, 2_080, 1_660),
  (5_000, 4_800, 3_000, 3_120, 2_500),
  (7_500, 7_200, 5_000, 5_200, 4_160),
  (10_000, 9_600, 7_500, 7_800, 6_240),
  (15_000, 14_400, 10_000, 10_400, 8_320),
  (20_000, 19_200, 15_000, 15_600, 12_480),
  (30_000, 28_800, 20_000, 20_800, 16_640),
  (50_000, 48_000, 30_000, 31_200, 24_960),
  (75_000, 72_000, 50_000, 52_000, 41_600),
  (100_000, 96_000, 75_000, 78_000, 62_400),
  (150_000, 144_000, 100_000, 104_000, 83_200),
  (200_000, 192_000, 150_000, 156_000, 124_800),
  (300_000, 288_000, 200_000, 208_000, 166_400),
  (500_000, 480_000, 300_000, 312_000, 249_600),
  (750_000, 720_000, 500_000, 520_000, 416_000),
  (1_000_000, 960_000, 750_000, 780_000, 624_000),
  (1_500_000, 1_440_000, 1_000_000, 1_040_000, 832_000),
  (2_000_000, 1_920_000, 1_500_000, 1_560_000, 1_248_000),
  (3_000_000, 2_880_000, 2_000_000, 2_080_000, 1_664_000),
]

def test_line_pairs_match_table():
  assert line_pairs(3_000_000) == [(u, l) for u, _, l, _, _ in PRICE_TABLE]

@pytest.mark.parametrize('upper, arm, lower, zone, second', PRICE_TABLE)
def test_prices_match_table(upper, arm, lower, zone, second):
  assert arm_price(upper) == arm
  assert zone_price(lower) == zone
  # 표의 2차 값은 zone_price의 -20%. 강사 반올림이 있어 ±0.5%
  assert second_buy_price(zone) == pytest.approx(second, rel=0.005)

def test_second_buy_price_rounds_down_to_tick():
  # 1,041 × 0.80 = 832.8 → 832 (2천 미만은 1원 단위)
  assert second_buy_price(1_041) == 832

def test_no_lines_below_1000():
  assert rn_lines(999) == []
  assert rn_lines(1_000) == [1_000]

def test_lines_extend_above_3_million():
  assert rn_lines(10_000_000)[-3:] == [5_000_000, 7_500_000, 10_000_000]
