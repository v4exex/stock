# DB · 네트워크 없이: 이어 받기 시작일, 행 묶음, 인자 해석만 확인한다
from datetime import date

from collect.investor import CHUNK_SIZE, chunks, parse_args, start_of
from models import InvestorDailyTrade

def test_start_prefers_override_then_last_saved_then_first_daily():
  first, last, override = date(2019, 3, 5), date(2026, 12, 8), date(2024, 1, 2)
  assert start_of(last, first, override) == override
  assert start_of(last, first, None) == last
  assert start_of(None, first, None) == first   # 처음 받는 종목은 일봉이 시작된 날부터 (상장 전 구간을 받지 않는다)

def test_chunks_stay_under_postgres_parameter_limit():
  columns = len(InvestorDailyTrade.__table__.columns)
  assert CHUNK_SIZE * columns <= 65_535
  assert [len(c) for c in chunks([{}] * (CHUNK_SIZE * 2 + 1))] == [CHUNK_SIZE, CHUNK_SIZE, 1]

def test_parse_args_splits_date_and_codes():
  assert parse_args(['20200101', '005930', '000660']) == (date(2020, 1, 1), ['005930', '000660'])
  assert parse_args([]) == (None, [])
