# DB · 네트워크 없이: 시작일 계산과 인자 해석만 확인한다
from datetime import date

from collect.disclosure import CHUNK_SIZE, DEFAULT_START, chunks, parse_args, start_of

def test_start_is_2020_when_nothing_saved():
  assert start_of(None, None) == DEFAULT_START == date(2020, 1, 1)

def test_start_is_last_saved_day_and_override_wins():
  assert start_of(date(2026, 12, 8), None) == date(2026, 12, 8)
  assert start_of(date(2026, 12, 8), date(2021, 1, 1)) == date(2021, 1, 1)

def test_parse_args_splits_date_and_codes():
  assert parse_args(['20210101', '005930', '000660']) == (date(2021, 1, 1), ['005930', '000660'])
  assert parse_args([]) == (None, [])

def test_chunks_keep_each_insert_under_postgres_parameter_limit():
  parts = chunks([{'n': i} for i in range(10000)])
  assert sum(len(p) for p in parts) == 10000
  assert all(len(p) * 8 <= 65535 for p in parts) and CHUNK_SIZE * 8 <= 65535
  assert chunks([]) == []
