# rn기법.md 7절: 신호 후 미매수 선은 기법상 반등(신호 후 전날까지 최저 저가 대비 고가 +15%)이 나올 때까지 기억한다
from rn.missed import track_missed
from rn.state import Candle, Signal

def signal(date, lower=30_000):
  return Signal(date, lower, 50_000, 31_200)

def test_signal_day_is_remembered_with_its_low():
  assert track_missed([Candle(1, 32_000, 29_000)], [signal(1)]) == {30_000: 29_000}

def test_signal_day_does_not_check_rebound():
  # 신호 당일은 비교할 전날 저점이 없다: 고가가 저가보다 15% 넘게 높아도 지우지 않는다
  assert 34_000 > 29_000 * 1.15
  assert track_missed([Candle(1, 34_000, 29_000)], [signal(1)]) == {30_000: 29_000}

def test_lowest_low_follows_new_lows():
  candles = [Candle(1, 32_000, 29_000), Candle(2, 29_500, 27_000)]
  assert track_missed(candles, [signal(1)]) == {30_000: 27_000}

def test_rebound_removes_line():
  # 최저 저가 29,000 × 1.15 = 33,350 이상 고가
  candles = [Candle(1, 32_000, 29_000), Candle(2, 33_350, 30_000)]
  assert track_missed(candles, [signal(1)]) == {}

def test_not_enough_rebound_keeps_line():
  candles = [Candle(1, 32_000, 29_000), Candle(2, 33_349, 30_000)]
  assert track_missed(candles, [signal(1)]) == {30_000: 29_000}

def test_today_low_counts_only_from_next_day():
  # 2일차: 저가 20,000 → 고가 25,000은 오늘 저가 대비 +25%지만 전날까지 최저(29,000) 기준이라 반등 아님
  candles = [Candle(1, 32_000, 29_000), Candle(2, 25_000, 20_000)]
  assert track_missed(candles, [signal(1)]) == {30_000: 20_000}

def test_carries_previous_state_without_mutating_it():
  before = {30_000: 29_000}
  assert track_missed([Candle(2, 30_000, 28_000)], [], before) == {30_000: 28_000}
  assert before == {30_000: 29_000}
