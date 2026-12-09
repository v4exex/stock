# DB · 네트워크 없이: 시작일 계산과 인자 해석만 확인한다
from datetime import date

from collect.disclosure import DEFAULT_START, parse_args, start_of

def test_start_is_2020_when_nothing_saved():
  assert start_of(None, None) == DEFAULT_START == date(2020, 1, 1)

def test_start_is_last_saved_day_and_override_wins():
  assert start_of(date(2026, 12, 8), None) == date(2026, 12, 8)
  assert start_of(date(2026, 12, 8), date(2021, 1, 1)) == date(2021, 1, 1)

def test_parse_args_splits_date_and_codes():
  assert parse_args(['20210101', '005930', '000660']) == (date(2021, 1, 1), ['005930', '000660'])
  assert parse_args([]) == (None, [])
