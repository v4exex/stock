# 대시보드 지수(kis.market_index): 요청 모양 · 응답 정리 · 한 지수 실패. 네트워크 없음
from datetime import date

from kis.market_index import INDICES, RETRIES, fetch_all, fetch_index, parse_body, polite, request_of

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

INVESTOR_BODY = {'output': [{'stck_bsop_date': '20261217', 'prsn_ntby_tr_pbmn': '-376760', 'frgn_ntby_tr_pbmn': '-482208',
                             'orgn_ntby_tr_pbmn': '837421', 'bank_ntby_tr_pbmn': '1'},
                            {'stck_bsop_date': '20261216', 'prsn_ntby_tr_pbmn': '5'}]}

def fake_get(fail_iscd=None, fail_investor=False):
  def get(path, tr_id, params):
    if params.get('FID_INPUT_ISCD') == fail_iscd:
      raise RuntimeError('KIS 오류')
    if tr_id == 'FHPTJ04040000':
      if fail_investor:
        raise RuntimeError('수급 오류')
      return INVESTOR_BODY
    return {'output1': {}, 'output2': []}
  return get

def test_domestic_index_gets_latest_investor_flow_only():
  item = fetch_index(KOSPI, TODAY, fake_get())
  assert item['investor'] == {'stck_bsop_date': '20261217', 'prsn_ntby_tr_pbmn': '-376760', 'frgn_ntby_tr_pbmn': '-482208', 'orgn_ntby_tr_pbmn': '837421'}
  assert 'investor' not in fetch_index(NASDAQ, TODAY, fake_get())

def test_investor_request_uses_market_code():
  calls = []
  def get(path, tr_id, params):
    calls.append((tr_id, params))
    return INVESTOR_BODY if tr_id == 'FHPTJ04040000' else {'output1': {}, 'output2': []}
  fetch_index(INDICES[1], TODAY, get)   # 코스닥
  tr_id, params = calls[-1]
  assert tr_id == 'FHPTJ04040000' and params['FID_INPUT_ISCD_1'] == 'KSQ' and params['FID_INPUT_ISCD'] == params['FID_INPUT_ISCD_2'] == '1001'
  assert params['FID_INPUT_DATE_1'] == params['FID_INPUT_DATE_2'] == '20261217'

def test_investor_failure_keeps_the_index():
  item = fetch_index(KOSPI, TODAY, fake_get(fail_investor=True))
  assert 'error' not in item and 'output1' in item and item['investor_error'].startswith('수급 조회 실패')

def test_gold_is_listed():
  gold = next(i for i in INDICES if i.key == 'GOLD')
  assert (gold.mrkt_div, gold.iscd) == ('N', 'NYGOLD')

def test_nasdaq_100_comes_right_after_nasdaq():
  keys = [i.key for i in INDICES]
  assert keys[keys.index('NASDAQ') + 1] == 'NDX'
  assert next(i for i in INDICES if i.key == 'NDX').iscd == 'NDX'

def test_one_failure_does_not_hide_the_others():
  get = fake_get(fail_iscd='VIX')
  items = fetch_all(TODAY, get, sleep=lambda _: None)
  assert len(items) == len(INDICES)
  vix = next(i for i in items if i['key'] == 'VIX')
  assert vix['error'].startswith('조회 실패') and 'output1' not in vix
  assert all('error' not in i for i in items if i['key'] != 'VIX')
  assert fetch_index(KOSPI, TODAY, get)['name'] == '코스피'

def test_polite_retries_a_one_off_rejection_and_waits_between_calls():
  # 한투 초당 제한으로 한 번 거절돼도 다시 시도해 성공한다
  waits, calls = [], []
  def get(path, tr_id, params):
    calls.append(1)
    if len(calls) == 1:
      raise RuntimeError('KIS 오류 EGW00201: 초당 거래건수를 초과하였습니다')
    return {'ok': True}
  assert polite(get, sleep=waits.append)('/p', 'T', {}) == {'ok': True}
  assert len(calls) == 2 and waits[0] > 0 and len(waits) == 3   # 쉬기 · 실패 뒤 더 쉬기 · 쉬기

def test_polite_gives_up_after_retries():
  calls = []
  def get(path, tr_id, params):
    calls.append(1)
    raise RuntimeError('계속 실패')
  try:
    polite(get, sleep=lambda _: None)('/p', 'T', {})
    assert False, '오류가 나야 한다'
  except RuntimeError:
    assert len(calls) == RETRIES
