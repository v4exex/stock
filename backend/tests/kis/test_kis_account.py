# 네트워크 없이: 계좌번호 형식, 잔고 · 매수가능 응답 변환, 요청 값만 확인한다
import pytest

from kis.account import Account, balance_lines, fetch_balance, fetch_buyable, parse_account, parse_balance

HOLDING = {'pdno': '005930', 'prdt_name': '삼성전자', 'hldg_qty': '10', 'ord_psbl_qty': '10', 'pchs_avg_pric': '70000.0000',
           'pchs_amt': '700000', 'prpr': '72000', 'evlu_amt': '720000', 'evlu_pfls_amt': '20000', 'evlu_pfls_rt': '2.86', 'loan_dt': ''}
SOLD_TODAY = {**HOLDING, 'pdno': '000660', 'hldg_qty': '0'}
SUMMARY = {'dnca_tot_amt': '5000000', 'tot_evlu_amt': '5720000', 'scts_evlu_amt': '720000', 'nass_amt': '5720000'}
BODY = {'rt_cd': '0', 'output1': [HOLDING, SOLD_TODAY], 'output2': [SUMMARY]}
ACCOUNT = Account('12345678', '01')

def test_parse_account_splits_number_and_product_code():
  assert parse_account(' 12345678-01 ') == ACCOUNT

@pytest.mark.parametrize('text', [None, '', '12345678', '1234567-01', '12345678-1', 'abcdefgh-01', '12345678-01-02'])
def test_parse_account_rejects_bad_format_in_korean(text):
  with pytest.raises(ValueError, match='KIS_ACCOUNT_NO'):
    parse_account(text)

def test_parse_balance_converts_numbers_and_drops_zero_holdings():
  balance = parse_balance(BODY)
  assert [h['pdno'] for h in balance.holdings] == ['005930']
  assert balance.holdings[0]['hldg_qty'] == 10 and balance.holdings[0]['pchs_avg_pric'] == 70000.0
  assert balance.summary['dnca_tot_amt'] == 5_000_000 and balance.summary['tot_evlu_amt'] == 5_720_000

def test_parse_balance_of_empty_account():
  balance = parse_balance({'rt_cd': '0', 'output1': [], 'output2': [{'dnca_tot_amt': '0', 'tot_evlu_amt': '0'}]})
  assert balance.holdings == [] and balance.summary['dnca_tot_amt'] == 0

def test_fetch_balance_sends_account_and_real_tr_id_without_leaking_it_in_result():
  calls = []
  def get(path, tr_id, params):
    calls.append((path, tr_id, params))
    return BODY
  fetch_balance(ACCOUNT, get)
  path, tr_id, params = calls[0]
  assert path.endswith('/trading/inquire-balance') and tr_id == 'TTTC8434R'
  assert params['CANO'] == '12345678' and params['ACNT_PRDT_CD'] == '01' and params['INQR_DVSN'] == '02'

def test_fetch_buyable_uses_market_order_type_and_converts_numbers():
  calls = []
  def get(path, tr_id, params):
    calls.append((tr_id, params))
    return {'rt_cd': '0', 'output': {'ord_psbl_cash': '1000000', 'nrcvb_buy_amt': '900000', 'nrcvb_buy_qty': '12', 'max_buy_qty': '20', 'cma_evlu_amt': '0'}}
  got = fetch_buyable(ACCOUNT, '005930', 72000, get)
  assert calls[0][0] == 'TTTC8908R' and calls[0][1]['ORD_DVSN'] == '01' and calls[0][1]['PDNO'] == '005930' and calls[0][1]['ORD_UNPR'] == '72000'
  assert got == {'ord_psbl_cash': 1_000_000, 'nrcvb_buy_amt': 900_000, 'nrcvb_buy_qty': 12, 'max_buy_qty': 20}

def test_balance_lines_do_not_include_account_number():
  text = '\n'.join(balance_lines(parse_balance(BODY)))
  assert '5,000,000원' in text and '삼성전자' in text and '12345678' not in text
