# DB · 네트워크 없이: 시작일 계산만 확인한다 (나머지 순수 함수는 공시와 같은 것을 쓴다)
from datetime import date

from collect.disclosure import start_of
from collect.news import DEFAULT_DAYS, default_start

TODAY = date(2026, 12, 14)

def test_first_run_goes_back_30_days():
  assert DEFAULT_DAYS == 30 and default_start(TODAY) == date(2026, 11, 14)

def test_start_prefers_override_then_last_saved_then_default():
  fallback = default_start(TODAY)
  assert start_of(None, None, fallback) == date(2026, 11, 14)
  assert start_of(date(2026, 12, 10), None, fallback) == date(2026, 12, 10)
  assert start_of(date(2026, 12, 10), date(2026, 9, 1), fallback) == date(2026, 9, 1)
