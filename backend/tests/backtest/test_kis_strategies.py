# DB 없이: 한투 전략 지표와 9종 진입 · 청산 조건, 후보 만들기를 확인한다
from pytest import approx

from backtest.kis_strategies.candidates import entry_positions
from backtest.kis_strategies.indicators import cross_above, disparity, pct_change, prior_max, rolling_std, sma, streak, strong_close_ratio
from backtest.kis_strategies.strategies import SPECS, Bars

def bars(closes, highs=None, lows=None, opens=None) -> Bars:
  return Bars(opens or closes, highs or closes, lows or closes, closes)

def spec(key: str):
  return next(s for s in SPECS if s.key == key)

def test_sma_and_pct_change_leave_none_before_enough_days():
  assert sma([1, 2, 3, 4], 2) == [None, 1.5, 2.5, 3.5]
  assert pct_change([100, 110, 99], 1) == [None, approx(0.1), approx(-0.1)]

def test_rolling_std_is_sample_std():
  out = rolling_std([None, 1.0, 2.0, 3.0], 3)
  assert out[:3] == [None, None, None]
  assert out[3] == 1.0   # 1, 2, 3 의 표본 표준편차

def test_prior_max_excludes_today():
  assert prior_max([1, 5, 2, 3, 9], 2) == [None, None, 5, 5, 3]

def test_streak_counts_consecutive_moves():
  assert streak([1, 2, 3, 3, 2, 1], True) == [0, 1, 2, 0, 0, 0]
  assert streak([1, 2, 3, 3, 2, 1], False) == [0, 0, 0, 0, 1, 2]

def test_strong_close_ratio_and_flat_day():
  assert strong_close_ratio([10, 5], [0, 5], [8, 5]) == [0.8, 0.5]

def test_cross_above_needs_previous_day_at_or_below():
  assert cross_above([1, 2, 3, 4], [2, 2, 2, 2]) == [False, False, True, False]

def test_disparity_is_percent_of_moving_average():
  assert disparity([10, 10, 8], 3)[2] == 8 / (28 / 3) * 100

def test_golden_cross_enters_on_cross_and_exits_on_reverse():
  closes = [10] * 20 + [20, 30] + [1] * 6
  signals = spec('golden_cross').signals(bars(closes))
  assert signals.entry[20] and not signals.entry[21]
  assert signals.exit[25] and not signals.exit[24]   # 5일선이 24일째까지는 위, 25일째 20일선 아래로

def test_momentum_enters_above_30_percent_in_60_days():
  closes = [100] * 60 + [131, 100]
  signals = spec('momentum').signals(bars(closes))
  assert signals.entry[60] and not signals.entry[61]

def test_week52_high_breaks_prior_252_day_high_not_today():
  closes = [100] * 252 + [101, 100]
  signals = spec('week52_high').signals(bars(closes, highs=[100] * 252 + [101, 100]))
  assert signals.entry[252] and not signals.entry[253]
  assert signals.exit[253]   # 오늘 종가가 직전 고가(101)보다 낮다

def test_disparity_strategy_buys_below_90_sells_above_110():
  closes = [100] * 19 + [80, 130]
  signals = spec('disparity').signals(bars(closes))
  assert signals.entry[19] and signals.exit[20]

def test_strong_close_enters_at_80_percent_exits_below_50():
  s = spec('strong_close').signals(bars([9, 4], highs=[10, 10], lows=[0, 0]))
  assert s.entry == [True, False] and s.exit == [False, True]

def test_mean_reversion_thresholds():
  closes = [100, 100, 100, 100, 90, 120]
  signals = spec('mean_reversion').signals(bars(closes))
  assert signals.entry[4] and signals.exit[5]

def test_trend_filter_needs_both_conditions():
  closes = [100] * 60 + [110, 105, 90, 85]
  signals = spec('trend_filter').signals(bars(closes))
  assert signals.entry[60] and not signals.entry[61]   # 61: MA60 위지만 하락한 날
  assert signals.exit[62] and signals.exit[63]

def test_consecutive_enters_after_five_up_days():
  signals = spec('consecutive').signals(bars([1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1]))
  assert signals.entry[5] and not signals.entry[4]
  assert signals.exit[10] and not signals.exit[9]

def test_volatility_needs_calm_period_then_3_percent_jump():
  closes = [100.0] * 11 + [104.0, 100.0]
  signals = spec('volatility').signals(bars(closes))
  assert signals.entry[11] and not signals.entry[10]   # 10일 표준편차 0.0126 < 0.02 이고 +4%
  assert signals.exit[12] and not signals.exit[11]       # 다음 날 -3.8% 하락 → 청산 조건

def test_entry_positions_need_signal_universe_and_next_day():
  assert entry_positions([True, True, True, False], [True, False, True, True], 4) == [1, 3]
  assert entry_positions([False, False, True], [True, True, True], 3) == []   # 마지막 날 신호는 다음 일봉이 없다
