# 네트워크 없이: 응답 변환, 0인 행 처리, 30건 단위 페이징을 확인한다
from datetime import date, timedelta

import kis.investor as investor
from kis.investor import PAGE_SIZE, fetch_range, has_trades, parse_rows, to_row

ITEM = {'stck_bsop_date': '20261209', 'frgn_ntby_qty': '-687747', 'orgn_ntby_qty': '-1732537', 'prsn_ntby_qty': '2287148',
        'frgn_ntby_tr_pbmn': '-125193', 'orgn_ntby_tr_pbmn': '-316035', 'prsn_ntby_tr_pbmn': '416926', 'stck_clpr': '182400'}

def test_to_row_keeps_api_names_and_converts_numbers():
  row = to_row('005930', ITEM)
  assert row == {'stck_shrn_iscd': '005930', 'stck_bsop_date': date(2026, 12, 9), 'frgn_ntby_qty': -687747, 'orgn_ntby_qty': -1732537,
                 'prsn_ntby_qty': 2287148, 'frgn_ntby_tr_pbmn': -125193, 'orgn_ntby_tr_pbmn': -316035, 'prsn_ntby_tr_pbmn': 416926}

def test_blank_numbers_become_zero():
  assert to_row('005930', {'stck_bsop_date': '20261209'})['frgn_ntby_qty'] == 0

def test_parse_rows_drops_rows_without_date_but_keeps_all_zero_rows():
  zero = {'stck_bsop_date': '20100104', 'frgn_ntby_qty': '0', 'orgn_ntby_qty': '0', 'prsn_ntby_qty': '0'}
  assert len(parse_rows('005930', [ITEM, zero, {'stck_bsop_date': ''}, {}])) == 2

def test_has_trades_needs_any_nonzero_value():
  assert has_trades(to_row('X', ITEM))
  assert not has_trades(to_row('X', {'stck_bsop_date': '20100104'}))

def test_fetch_page_sends_end_date_and_ignores_start(monkeypatch):
  calls = []
  def fake_get(path, tr_id, params):
    calls.append((path, tr_id, params))
    return {'rt_cd': '0', 'output2': [ITEM]}
  monkeypatch.setattr(investor, 'kis_get', fake_get)
  rows = investor.fetch_page('005930', date(2020, 1, 1), date(2026, 12, 9))
  path, tr_id, params = calls[0]
  assert path.endswith('/investor-trade-by-stock-daily') and tr_id == 'FHPTJ04160001'
  assert params['FID_INPUT_ISCD'] == '005930' and params['FID_INPUT_DATE_1'] == '20261209' and len(rows) == 1

def _fake_fetch(days: int, listed_after: int = 0):
  # 거래일(=달력일, 단순화) days건. 인덱스가 listed_after보다 작은 날(상장 전)과 5건 구간의 거래정지일은 값이 모두 0이다
  base = date(2024, 1, 1)
  rows = []
  for i in range(days):
    zero = i < listed_after or 40 <= i < 45
    rows.append({'stck_shrn_iscd': 'X', 'stck_bsop_date': base + timedelta(days=i), **{c: 0 if zero else 1 for c in investor.INT_COLUMNS}})
  def fetch(code, start, end):
    return sorted((r for r in rows if r['stck_bsop_date'] <= end), key=lambda r: r['stck_bsop_date'], reverse=True)[:PAGE_SIZE]
  return fetch, rows, base

def test_fetch_range_pages_back_in_30s_and_drops_zero_days_without_stopping_early():
  fetch, rows, base = _fake_fetch(100, listed_after=10)
  got = fetch_range('X', base, base + timedelta(days=99), fetch=fetch)
  expected = [r for r in rows if has_trades(r)]
  assert got == expected and len(got) == 85   # 100 - 상장 전 10 - 거래정지 5. 거래정지 구간(40~44)이 페이지 가운데 있어도 끝으로 오해하지 않는다

def test_fetch_range_stops_at_start():
  fetch, rows, base = _fake_fetch(100)
  start = base + timedelta(days=60)
  got = fetch_range('X', start, base + timedelta(days=99), fetch=fetch)
  assert got[0]['stck_bsop_date'] == start and len(got) == 40
