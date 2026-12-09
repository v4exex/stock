# DB · 네트워크 없이: 받기 시작일 계산만 확인한다
from datetime import date

from collect_index import DEFAULT_START, start_of

def test_start_is_default_when_nothing_saved():
  assert start_of(None, None) == DEFAULT_START == date(2010, 1, 1)

def test_start_is_last_saved_day_to_overwrite_with_confirmed_value():
  assert start_of(date(2026, 12, 8), None) == date(2026, 12, 8)

def test_override_wins_over_saved_day():
  assert start_of(date(2026, 12, 8), date(2020, 1, 1)) == date(2020, 1, 1)
