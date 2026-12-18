# rn기법.md 14절 5 · 6번 (선 상태 처리). 직접 만든 가짜 일봉으로 확인한다
from rn.state import Candle, scan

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

def test_latest_touch_start_is_first_day_of_latest_touch_run():
  from rn.state import latest_touch_start
  # 100,000의 -4% = 96,000 이상이 터치. 저가가 96,000의 10% 아래(86,400 이하)로 내려가면 구간이 끝난다
  candles = [Candle(1, 97000, 90000), Candle(2, 90000, 85000), Candle(3, 96000, 88000), Candle(4, 80000, 70000)]
  assert latest_touch_start(candles, 100000) == 3   # 2일째에 끝난 구간 뒤 3일째가 새 구간
  assert latest_touch_start(candles, 150000) is None

def test_latest_touch_start_stays_at_first_day_while_run_continues():
  from rn.state import latest_touch_start
  candles = [Candle(1, 97000, 90000), Candle(2, 94000, 90000), Candle(3, 98000, 92000), Candle(4, 80000, 70000)]
  assert latest_touch_start(candles, 100000) == 1   # 2일째는 안 닿았지만 10% 넘게 빠지지 않았다 → 같은 구간. 마지막 날 하락은 구간만 끝낸다

def test_latest_touch_start_ignores_old_run():
  from rn.state import latest_touch_start
  candles = [Candle(1, 97000, 80000), Candle(2, 90000, 80000), Candle(3, 96000, 90000), Candle(4, 97000, 91000)]
  assert latest_touch_start(candles, 100000) == 3   # 1일째 구간은 같은 날 저가 80,000으로 끝났다

# ── 대기 유효기간 (ARM_MAX_DAYS) ──

from datetime import date, timedelta

D0 = date(2024, 1, 1)

def dc(offset: int, high: int, low: int) -> Candle:
  return Candle(D0 + timedelta(days=offset), high, low)

TOUCH = dc(0, 48_000, 40_000)       # 5만 선(U)의 조건 성립가 48,000 터치 → 3만 선(L) 대기
def only30(signals):
  return [s for s in signals if s.lower == 30_000]

def test_signal_records_last_upper_touch_date():
  signals, _ = scan([TOUCH, dc(2, 40_000, 31_000)])
  assert only30(signals)[0].armed_since == D0

def test_no_limit_by_default_even_after_a_long_time():
  signals, _ = scan([TOUCH, dc(500, 40_000, 31_000)])
  assert len(only30(signals)) == 1

def test_expired_line_gives_no_signal():
  signals, armed = scan([TOUCH, dc(101, 40_000, 31_000)], max_days=100)
  assert only30(signals) == [] and 30_000 not in armed

def test_signal_on_exact_limit_day_is_allowed():
  signals, _ = scan([TOUCH, dc(100, 40_000, 31_000)], max_days=100)
  assert len(only30(signals)) == 1

def test_retouching_upper_resets_the_clock():
  candles = [TOUCH, dc(80, 48_500, 40_000), dc(160, 40_000, 31_000)]   # 80일째 다시 터치 → 160일째는 80일 경과
  signals, _ = scan(candles, max_days=100)
  assert [s.armed_since for s in only30(signals)] == [D0 + timedelta(days=80)]

def test_expired_then_retouched_same_day_rearms_without_fill():
  candles = [TOUCH, dc(101, 48_500, 31_000)]   # 만료일에 상단 재터치와 하단 터치가 같이 → 체결 기록 없음, 대기 유지
  signals, armed = scan(candles, max_days=100)
  assert only30(signals) == [] and 30_000 in armed

def test_expiry_applies_while_continuing_from_previous_state():
  _, armed = scan([TOUCH])
  signals, _ = scan([dc(300, 40_000, 31_000)], armed, max_days=100)
  # 이어받은 선의 터치일은 새 구간의 첫 일봉 날짜(300일째)로 본다 → 만료되지 않고 체결된다
  assert [x.armed_since for x in only30(signals)] == [D0 + timedelta(days=300)]
