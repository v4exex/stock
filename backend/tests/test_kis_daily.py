# 네트워크 없이: 응답 변환과 기간 나눠 받기만 확인한다
from datetime import date, timedelta
from decimal import Decimal

from kis_daily import PAGE_SIZE, fetch_range, parse_rows, to_row

ITEM = {
  'stck_bsop_date': '20240102', 'stck_clpr': '78600', 'stck_oprc': '79800', 'stck_hgpr': '79800', 'stck_lwpr': '78200',
  'acml_vol': '17142847', 'acml_tr_pbmn': '1353277300500', 'flng_cls_code': '00', 'prtt_rate': '0.00',
  'mod_yn': 'N', 'prdy_vrss_sign': '5', 'prdy_vrss': '-1400', 'revl_issu_reas': '',
}

def test_to_row_keeps_api_column_names_and_converts_numbers():
  row = to_row('005930', ITEM)
  assert row['stck_shrn_iscd'] == '005930'
  assert row['stck_bsop_date'] == date(2024, 1, 2)
  assert (row['stck_clpr'], row['acml_tr_pbmn'], row['prdy_vrss']) == (78600, 1353277300500, -1400)
  assert row['prtt_rate'] == Decimal('0.00')
  assert row['revl_issu_reas'] is None
  assert set(row) == set(ITEM) | {'stck_shrn_iscd'}

def test_parse_rows_drops_blank_date_rows():
  assert len(parse_rows('005930', [ITEM, {'stck_bsop_date': ''}, {}])) == 1

def _fake_fetch(all_days: list[date]):
  # 실제 API처럼 end 이하의 가장 최근 날짜부터 최대 100건, 최신순으로 돌려준다
  def fetch(code, start, end):
    days = sorted((d for d in all_days if start <= d <= end), reverse=True)[:PAGE_SIZE]
    return [{'stck_shrn_iscd': code, 'stck_bsop_date': d} for d in days]
  return fetch

def test_fetch_range_pages_back_and_returns_oldest_first_without_duplicates():
  days = [date(2024, 1, 1) + timedelta(days=i) for i in range(250)]
  rows = fetch_range('005930', days[0], days[-1], fetch=_fake_fetch(days))
  assert [r['stck_bsop_date'] for r in rows] == days

def test_fetch_range_stops_when_no_data():
  assert fetch_range('005930', date(2024, 1, 1), date(2024, 2, 1), fetch=_fake_fetch([])) == []
