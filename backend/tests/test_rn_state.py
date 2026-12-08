# rn기법.md 14절 5 · 6번 (선 상태 처리). 직접 만든 가짜 일봉으로 확인한다
from rn_state import Candle, scan

def signals_of(candles):
  return [(s.date, s.lower) for s in scan(candles)[0]]

def test_arm_then_fill_then_released():
  candles = [
    Candle(1, 48_000, 40_000),  # 5만 -4% 터치 → 3만 선 대기
    Candle(2, 40_000, 31_000),  # 3만 × 1.04 = 31,200 이하 → 체결, 해제
    Candle(3, 40_000, 31_000),  # 해제 뒤 상단 재터치 없이 재진입 → 체결 없음
  ]
  assert (2, 30_000) in signals_of(candles)
  assert (3, 30_000) not in signals_of(candles)

def test_pass_rule_skips_line_without_retouch():
  # 이수페타시스형: 5만 터치 → 3만 체결, 5만 터치 실패 → 3만 패스, 2만에서 체결
  candles = [
    Candle(1, 48_000, 40_000),
    Candle(2, 40_000, 31_000),  # 3만 체결
    Candle(3, 45_000, 32_000),  # 5만 -4%(48,000) 터치 실패
    Candle(4, 35_000, 31_000),  # 3만은 패스
    Candle(5, 25_000, 20_800),  # 2만 체결
  ]
  assert [(d, l) for d, l in signals_of(candles) if l in (20_000, 30_000)] == [(2, 30_000), (5, 20_000)]

def test_same_day_touch_records_no_fill_but_stays_armed():
  candles = [
    Candle(1, 48_000, 31_000),  # 상단과 하단을 같은 날 → 체결 기록 없음
    Candle(2, 40_000, 31_000),  # 대기 상태였으므로 다음 날 체결
  ]
  signals, armed = scan(candles[:1])
  assert 30_000 not in [s.lower for s in signals]
  assert 30_000 in armed
  assert (2, 30_000) in signals_of(candles)

def test_already_armed_line_fills_even_if_upper_touched_same_day():
  candles = [
    Candle(1, 48_000, 40_000),
    Candle(2, 48_000, 31_000),  # 전날부터 대기 → 체결
  ]
  assert (2, 30_000) in signals_of(candles)

def test_falling_chain_fills_lines_in_order():
  candles = [
    Candle(1, 96_000, 90_000),  # 10만 -4% 터치 → 아래 선들이 줄줄이 대기
    Candle(2, 90_000, 78_000),  # 7.5만 체결
    Candle(3, 80_000, 52_000),  # 5만 체결
    Candle(4, 55_000, 31_200),  # 3만 체결
  ]
  chain = [(d, l) for d, l in signals_of(candles) if l in (75_000, 50_000, 30_000)]
  assert chain == [(2, 75_000), (3, 50_000), (4, 30_000)]

def test_signal_carries_prices():
  signals, _ = scan([Candle(1, 48_000, 40_000), Candle(2, 40_000, 31_000)])
  signal = next(s for s in signals if s.lower == 30_000)
  assert (signal.upper, signal.zone_price) == (50_000, 31_200)

def test_no_signal_below_1000_lines():
  signals, armed = scan([Candle(1, 900, 100), Candle(2, 800, 50)])
  assert signals == [] and armed == frozenset()

def test_lowest_line_works():
  assert (2, 1_000) in signals_of([Candle(1, 1_440, 1_300), Candle(2, 1_300, 1_040)])

def test_continuing_from_previous_armed_equals_whole_run():
  candles = [Candle(1, 48_000, 40_000), Candle(2, 40_000, 31_000), Candle(3, 48_000, 40_000), Candle(4, 40_000, 31_000)]
  first, armed = scan(candles[:2])
  second, _ = scan(candles[2:], armed)
  assert first + second == scan(candles)[0]

def test_empty_candles():
  assert scan([]) == ([], frozenset())

def test_continuing_keeps_high_armed_line_when_next_window_is_low():
  _, armed = scan([Candle(1, 96_000, 90_000)])  # 7.5만 선 대기
  signals, _ = scan([Candle(2, 30_000, 20_000)], armed)
  assert 75_000 in [s.lower for s in signals]

def test_last_touch_date_is_latest_day_reaching_arm_price():
  from rn_state import last_touch_date
  candles = [Candle(1, 97000, 90000), Candle(2, 90000, 85000), Candle(3, 96000, 88000), Candle(4, 80000, 70000)]
  assert last_touch_date(candles, 100000) == 3   # 100,000의 -4% = 96,000 이상
  assert last_touch_date(candles, 150000) is None
