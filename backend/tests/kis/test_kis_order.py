# 네트워크 없이: 주문 요청 본문 · 응답 변환 · 보내기 전 검사만 확인한다
from datetime import date

import pytest

from kis.account import Account
from kis.order import (buy_body, cancel_body, cancel_order, fetch_executions, fetch_orders, order_line, order_status, place_buy, split_exchange,
                       to_order, validate_buy, validate_exchange)

ACCOUNT = Account('12345678', '01')
FILLED = {'ord_dt': '20261211', 'odno': '0000123', 'orgn_odno': '', 'pdno': '005930', 'prdt_name': '삼성전자', 'ord_dvsn_name': '지정가',
          'sll_buy_dvsn_cd_name': '현금매수', 'cncl_yn': '', 'ord_orgno': '91252', 'ord_tmd': '101500',
          'ord_qty': '10', 'ord_unpr': '70000', 'tot_ccld_qty': '10', 'tot_ccld_amt': '700000', 'rmn_qty': '0', 'cnc_cfrm_qty': '0'}

def test_buy_body_is_uppercase_strings_with_limit_order():
  body = buy_body(ACCOUNT, '005930', 3, 1000)
  assert body['CANO'] == '12345678' and body['ACNT_PRDT_CD'] == '01' and body['PDNO'] == '005930'
  assert body['ORD_DVSN'] == '00' and body['ORD_QTY'] == '3' and body['ORD_UNPR'] == '1000' and body['EXCG_ID_DVSN_CD'] == 'KRX'
  assert all(isinstance(v, str) for v in body.values())

def test_place_buy_uses_real_buy_tr_id_and_lowercases_response():
  calls = []
  def post(path, tr_id, body):
    calls.append((path, tr_id))
    return {'rt_cd': '0', 'output': {'KRX_FWDG_ORD_ORGNO': '91252', 'ODNO': '0000123', 'ORD_TMD': '101500'}}
  result = place_buy(ACCOUNT, '005930', 1, 1000, post)
  assert calls == [('/uapi/domestic-stock/v1/trading/order-cash', 'TTTC0012U')]
  assert result == {'krx_fwdg_ord_orgno': '91252', 'odno': '0000123', 'ord_tmd': '101500'}

def test_cancel_is_all_quantity_with_zero_qty_and_price():
  body = cancel_body(ACCOUNT, '91252', '0000123')
  assert body['RVSE_CNCL_DVSN_CD'] == '02' and body['QTY_ALL_ORD_YN'] == 'Y' and body['ORD_QTY'] == '0' and body['ORD_UNPR'] == '0'
  assert body['ORGN_ODNO'] == '0000123' and body['KRX_FWDG_ORD_ORGNO'] == '91252'

def test_cancel_order_uses_real_cancel_tr_id():
  calls = []
  def post(path, tr_id, body):
    calls.append(tr_id)
    return {'rt_cd': '0', 'output': {'KRX_FWDG_ORD_ORGNO': '91252', 'ODNO': '0000124', 'ORD_TMD': '101600'}}
  assert cancel_order(ACCOUNT, '91252', '0000123', post)['odno'] == '0000124' and calls == ['TTTC0013U']

def test_fetch_orders_sends_day_account_and_converts_numbers():
  calls = []
  def get(path, tr_id, params):
    calls.append((tr_id, params))
    return {'rt_cd': '0', 'output1': [FILLED], 'output2': {}}
  orders = fetch_orders(ACCOUNT, date(2026, 12, 11), '005930', get=get)
  tr_id, params = calls[0]
  assert tr_id == 'TTTC0081R' and params['INQR_STRT_DT'] == '20261211' == params['INQR_END_DT'] and params['PDNO'] == '005930'
  assert orders[0]['ord_qty'] == 10 and orders[0]['tot_ccld_qty'] == 10 and orders[0]['ord_orgno'] == '91252'

def test_status_texts():
  assert order_status(to_order(FILLED)) == '전량 체결'
  assert order_status(to_order({**FILLED, 'tot_ccld_qty': '0', 'rmn_qty': '10'})) == '미체결'
  assert order_status(to_order({**FILLED, 'tot_ccld_qty': '4'})) == '일부 체결 4/10주'
  assert order_status(to_order({**FILLED, 'cncl_yn': 'Y'})) == '취소됨'

def test_order_line_shows_key_facts():
  line = order_line(to_order(FILLED))
  assert '005930' in line and '10주 @70,000원' in line and '전량 체결' in line and '0000123' in line

@pytest.mark.parametrize('code, qty, price, word', [('5930', 1, 1000, '6자리'), ('005930', 0, 1000, '1 이상'), ('005930', 1, 70_050, '호가')])
def test_validate_buy_rejects_bad_input_in_korean(code, qty, price, word):
  assert word in validate_buy(code, qty, price)

def test_validate_buy_accepts_valid_tick():
  assert validate_buy('005930', 1, 70_000) is None and validate_buy('000000', 1, 1_000) is None

def test_exchange_is_chosen_for_buy_and_cancel():
  assert buy_body(ACCOUNT, '005930', 1, 1000, 'NXT')['EXCG_ID_DVSN_CD'] == 'NXT'
  assert cancel_body(ACCOUNT, '91252', '0000123', 'KRX')['EXCG_ID_DVSN_CD'] == 'KRX'

def test_list_looks_at_all_exchanges():
  seen = []
  fetch_orders(ACCOUNT, date(2026, 12, 11), get=lambda path, tr_id, params: seen.append(params) or {'output1': []})
  assert seen[0]['EXCG_ID_DVSN_CD'] == 'ALL'

def test_split_exchange_takes_option_out_of_args():
  assert split_exchange(['005930', '1000', '1']) == (['005930', '1000', '1'], 'KRX')
  assert split_exchange(['005930', '--거래소', 'nxt', '1000', '1']) == (['005930', '1000', '1'], 'NXT')

def test_validate_exchange_rejects_unknown_in_korean():
  assert validate_exchange('NXT') is None and '거래소' in validate_exchange('ALL')

def test_status_is_cancelled_when_nothing_filled_and_nothing_remains():
  # 실제 한투 응답: 취소된 원주문은 cncl_yn이 빈 값이고 잔량만 0이 된다
  assert order_status(to_order({**FILLED, 'tot_ccld_qty': '0', 'rmn_qty': '0'})) == '취소됨'
  assert order_status(to_order({**FILLED, 'tot_ccld_qty': '0', 'rmn_qty': '10'})) == '미체결'

def test_fetch_executions_asks_filled_only_for_a_range():
  calls = []
  def get(path, tr_id, params):
    calls.append((tr_id, params))
    return {'output1': [FILLED]}
  rows = fetch_executions(ACCOUNT, '005930', date(2026, 10, 1), date(2026, 12, 11), get=get)
  tr_id, params = calls[0]
  assert tr_id == 'TTTC0081R' and (params['INQR_STRT_DT'], params['INQR_END_DT']) == ('20261001', '20261211')
  assert params['CCLD_DVSN'] == '01' and params['PDNO'] == '005930' and rows[0]['tot_ccld_amt'] == 700000

def test_fetch_executions_before_three_months_uses_other_tr():
  seen = []
  get = lambda path, tr_id, params: seen.append(tr_id) or {'output1': []}
  fetch_executions(ACCOUNT, '005930', date(2026, 1, 1), date(2026, 9, 1), get=get, before=True)
  fetch_executions(ACCOUNT, '005930', date(2026, 1, 1), date(2026, 9, 1), get=get, before=True, mock=True)
  assert seen == ['CTSC9215R', 'VTSC9215R']
