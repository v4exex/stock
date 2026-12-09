# 네트워크 없이: 응답 변환과 50건씩 기간 나눠 받기만 확인한다
from datetime import date, timedelta
from decimal import Decimal

from kis_index import PAGE_SIZE, fetch_range, parse_rows, to_row

ITEM = {
  'stck_bsop_date': '20201230', 'bstp_nmix_prpr': '2873.47', 'bstp_nmix_oprc': '2820.36',
  'bstp_nmix_hgpr': '2878.21', 'bstp_nmix_lwpr': '2809.35', 'acml_vol': '1074033', 'acml_tr_pbmn': '17928854', 'mod_yn': 'N',
}

def test_to_row_keeps_api_column_names_and_converts_numbers():
  row = to_row('0001', ITEM)
  assert row['bstp_cls_code'] == '0001'
  assert row['stck_bsop_date'] == date(2020, 12, 30)
  assert (row['bstp_nmix_prpr'], row['bstp_nmix_lwpr']) == (Decimal('2873.47'), Decimal('2809.35'))
  assert (row['acml_vol'], row['acml_tr_pbmn']) == (1074033, 17928854)
  assert set(row) == set(ITEM) | {'bstp_cls_code'}

def test_to_row_blank_mod_yn_becomes_none():
  assert to_row('0001', {**ITEM, 'mod_yn': ''})['mod_yn'] is None

def test_parse_rows_drops_blank_date_rows():
  assert len(parse_rows('0001', [ITEM, {'stck_bsop_date': ''}, {}])) == 1

def _fake_fetch(all_days: list[date]):
  # 실제 API처럼 end 이하의 가장 최근 날짜부터 최대 50건, 최신순으로 돌려준다
  def fetch(code, start, end):
    days = sorted((d for d in all_days if start <= d <= end), reverse=True)[:PAGE_SIZE]
    return [{'bstp_cls_code': code, 'stck_bsop_date': d} for d in days]
  return fetch

def test_page_size_is_fifty():
  assert PAGE_SIZE == 50

def test_fetch_range_pages_back_in_fifties_and_returns_oldest_first_without_duplicates():
  days = [date(2024, 1, 1) + timedelta(days=i) for i in range(230)]
  rows = fetch_range('0001', days[0], days[-1], fetch=_fake_fetch(days))
  assert [r['stck_bsop_date'] for r in rows] == days

def test_fetch_range_stops_when_no_data():
  assert fetch_range('0001', date(2024, 1, 1), date(2024, 2, 1), fetch=_fake_fetch([])) == []
