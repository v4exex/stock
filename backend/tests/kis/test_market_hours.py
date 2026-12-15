# 장 마감 전후의 확정 상한과 확정 봉 거르기
from datetime import date, datetime

from kis.market_hours import KST, confirmed_rows, last_closed_date

def at(hour: int, minute: int, day=8) -> datetime:
  return datetime(2026, 12, day, hour, minute, tzinfo=KST)

def test_before_close_cutoff_is_yesterday():
  assert last_closed_date(at(14, 29)) == date(2026, 12, 7)
  assert last_closed_date(at(15, 29)) == date(2026, 12, 7)

def test_at_and_after_close_cutoff_is_today():
  assert last_closed_date(at(15, 30)) == date(2026, 12, 8)
  assert last_closed_date(at(23, 0)) == date(2026, 12, 8)

def test_other_timezone_is_converted_to_kst():
  from datetime import timezone
  utc = datetime(2026, 12, 8, 5, 0, tzinfo=timezone.utc)  # KST 14:00
  assert last_closed_date(utc) == date(2026, 12, 7)

def test_confirmed_rows_drops_rows_after_cutoff():
  rows = [{'stck_bsop_date': date(2026, 12, d)} for d in (4, 7, 8)]
  assert [r['stck_bsop_date'].day for r in confirmed_rows(rows, date(2026, 12, 7))] == [4, 7]

def test_market_is_open_only_on_weekdays_between_0900_and_1530():
  from kis.market_hours import is_market_open
  at = lambda y, m, d, h, mi: datetime(y, m, d, h, mi, tzinfo=KST)
  assert is_market_open(at(2026, 12, 15, 9, 0)) and is_market_open(at(2026, 12, 15, 15, 29))   # 화요일
  assert not is_market_open(at(2026, 12, 15, 8, 59)) and not is_market_open(at(2026, 12, 15, 15, 30))
  assert not is_market_open(at(2026, 12, 19, 10, 0))   # 토요일
