# 네트워크 없이: 응답 변환과 커서 페이징(최신순 40건, 끝 1건 겹침)만 확인한다
from datetime import date, timedelta

from kis.disclosure import DISCLOSURE_CODES, PAGE_SIZE, fetch_range, page_fetcher, parse_rows, to_row

ITEM = {
  'cntt_usiq_srno': '2024052116335740904', 'news_ofer_entp_code': 'F', 'data_dt': '20240521', 'data_tm': '163357',
  'hts_pbnt_titl_cntt': '삼성전자(주) 대표이사 변경(안내공시)', 'news_lrdv_code': '01', 'dorg': '거래소 공시', 'iscd1': '005930',
}

def test_to_row_keeps_api_names_and_converts_date():
  row = to_row('005930', ITEM)
  assert row['data_dt'] == date(2024, 5, 21) and row['iscd1'] == '005930'
  assert row['hts_pbnt_titl_cntt'].startswith('삼성전자') and row['news_lrdv_code'] == '01'

def test_blank_optional_fields_become_none():
  assert to_row('005930', {**ITEM, 'news_lrdv_code': '', 'dorg': ''})['dorg'] is None

def test_parse_rows_drops_rows_with_broken_date():
  assert len(parse_rows('034020', [ITEM, {**ITEM, 'data_dt': '60;20230'}])) == 1

def test_parse_rows_drops_rows_without_serial_or_date():
  assert len(parse_rows('005930', [ITEM, {'cntt_usiq_srno': '', 'data_dt': '20240101'}, {}])) == 1

def _fake_fetch(total: int):
  # 날짜가 하루씩 다른 공시 total건. 실제 API처럼 커서(날짜 · 시각) 이하를 최신순 40건, 커서 행도 포함해서 돌려준다
  base = date(2024, 1, 1)
  rows = [{'cntt_usiq_srno': str(i), 'iscd1': 'X', 'data_dt': base - timedelta(days=i), 'data_tm': '090000'} for i in range(total)]
  def fetch(code, day, time):
    pool = rows if day is None else [r for r in rows if (r['data_dt'], r['data_tm']) <= (day, time)]
    return pool[:PAGE_SIZE]
  return fetch, rows

def test_fetch_range_walks_back_with_cursor_and_dedupes_overlap():
  fetch, rows = _fake_fetch(100)
  got = fetch_range('X', date(2000, 1, 1), fetch=fetch)
  assert sorted(r['cntt_usiq_srno'] for r in got) == sorted(r['cntt_usiq_srno'] for r in rows)

def test_fetch_range_stops_at_start_and_drops_older_rows():
  fetch, _ = _fake_fetch(100)
  start = date(2024, 1, 1) - timedelta(days=50)
  got = fetch_range('X', start, fetch=fetch)
  assert len(got) == 51 and min(r['data_dt'] for r in got) == start

def test_fetch_range_empty_when_no_disclosures():
  assert fetch_range('X', date(2020, 1, 1), fetch=lambda c, d, t: []) == []

def test_both_exchange_and_kosdaq_disclosure_codes_are_fetched():
  assert DISCLOSURE_CODES == ('F', 'G')

def test_page_fetcher_fixes_provider_code(monkeypatch):
  seen = []
  monkeypatch.setattr('kis.disclosure.kis_get', lambda path, tr, params: seen.append(params['FID_NEWS_OFER_ENTP_CODE']) or {'output': []})
  page_fetcher('G')('000250', None, '')
  assert seen == ['G']

def test_parse_rows_drops_rows_without_title():
  assert parse_rows('000250', [{**ITEM, 'hts_pbnt_titl_cntt': ''}, {**ITEM, 'hts_pbnt_titl_cntt': None}]) == []
