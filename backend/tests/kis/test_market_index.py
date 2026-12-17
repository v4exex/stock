# 대시보드 지수(kis.market_index): 요청 모양 · 응답 정리 · 한 지수 실패. 네트워크 없음
from datetime import date

from kis.market_index import INDICES, fetch_all, fetch_index, parse_body, request_of

TODAY = date(2026, 12, 17)
KOSPI, NASDAQ = INDICES[0], INDICES[2]

def test_domestic_and_overseas_requests():
  path, tr_id, params = request_of(KOSPI, TODAY)
  assert tr_id == 'FHKUP03500100' and params['FID_COND_MRKT_DIV_CODE'] == 'U' and params['FID_INPUT_ISCD'] == '0001'
  assert params['FID_INPUT_DATE_2'] == '20261217' and params['FID_PERIOD_DIV_CODE'] == 'D'
  path, tr_id, params = request_of(NASDAQ, TODAY)
  assert tr_id == 'FHKST03030100' and (params['FID_COND_MRKT_DIV_CODE'], params['FID_INPUT_ISCD']) == ('N', 'COMP')

def test_parse_keeps_api_names_and_orders_oldest_first():
  body = {'output1': {'ovrs_nmix_prpr': '23448.50', 'ovrs_nmix_prdy_vrss': '342.07', 'prdy_ctrt': '1.48', 'prdy_vrss_sign': '2', 'extra': 'x'},
          'output2': [{'stck_bsop_date': '20261216', 'ovrs_nmix_prpr': '23448.50'}, {'stck_bsop_date': '20261215', 'ovrs_nmix_prpr': '23106.43'},
                      {'stck_bsop_date': ''}]}
  parsed = parse_body(NASDAQ, body)
  assert parsed['output1'] == {'ovrs_nmix_prpr': '23448.50', 'ovrs_nmix_prdy_vrss': '342.07', 'prdy_ctrt': '1.48', 'prdy_vrss_sign': '2'}
  assert [r['stck_bsop_date'] for r in parsed['output2']] == ['20261215', '20261216']

def test_domestic_uses_bstp_fields():
  body = {'output1': {'bstp_nmix_prpr': '5153.66', 'bstp_nmix_prdy_vrss': '113.97', 'bstp_nmix_prdy_ctrt': '2.26', 'prdy_vrss_sign': '2'},
          'output2': [{'stck_bsop_date': '20261217', 'bstp_nmix_prpr': '5153.66'}]}
  parsed = parse_body(KOSPI, body)
  assert parsed['output1']['bstp_nmix_prdy_ctrt'] == '2.26' and parsed['output2'] == [{'stck_bsop_date': '20261217', 'bstp_nmix_prpr': '5153.66'}]

def test_one_failure_does_not_hide_the_others():
  def get(path, tr_id, params):
    if params['FID_INPUT_ISCD'] == 'VIX':
      raise RuntimeError('KIS 오류')
    return {'output1': {}, 'output2': []}
  items = fetch_all(TODAY, get)
  assert len(items) == len(INDICES)
  vix = next(i for i in items if i['key'] == 'VIX')
  assert vix['error'].startswith('조회 실패') and 'output1' not in vix
  assert all('error' not in i for i in items if i['key'] != 'VIX')
  assert fetch_index(KOSPI, TODAY, get)['name'] == '코스피'
