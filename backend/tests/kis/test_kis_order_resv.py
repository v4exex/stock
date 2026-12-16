# 네트워크 없이: 예약주문 요청 본문 · 응답 변환 · 보내기 전 검사만 확인한다
from datetime import date, datetime

import pytest

from kis import order_resv
from kis.account import Account
from kis.market_hours import KST, is_resv_open
from kis.order_resv import cancel_resv, fetch_recent_resv, find_resv, place_resv_buy, refusal, resv_line, to_resv, validate_end

ACCOUNT = Account('12345678', '01')
TODAY = date(2026, 12, 16)   # 수요일
EVENING = datetime(2026, 12, 16, 16, 0, tzinfo=KST)
END = date(2027, 1, 15)
ITEM = {'rsvn_ord_seq': '0000088793', 'rsvn_ord_ord_dt': '20261217', 'rsvn_ord_rcit_dt': '20261216', 'rsvn_end_dt': '20270115',
        'pdno': '005930', 'kor_item_shtn_name': '삼성전자', 'sll_buy_dvsn_cd': '02', 'ord_dvsn_name': '지정가', 'odno': '',
        'prcs_rslt': '', 'rjct_rson2': '', 'cncl_ord_dt': '', 'ord_rsvn_qty': '3', 'ord_rsvn_unpr': '50000',
        'tot_ccld_qty': '0', 'tot_ccld_amt': '0'}

def recorder(output):
  calls = []
  def call(path, tr_id, data):
    calls.append((path, tr_id, data))
    return {'rt_cd': '0', 'output': output}
  return calls, call

def test_buy_sends_limit_cash_buy_with_end_date():
  calls, post = recorder({'RSVN_ORD_SEQ': '88793'})
  assert place_resv_buy(ACCOUNT, '005930', 3, 50_000, END, post) == {'rsvn_ord_seq': '88793'}
  path, tr_id, body = calls[0]
  assert path.endswith('/order-resv') and tr_id == 'CTSC0008U'
  assert (body['SLL_BUY_DVSN_CD'], body['ORD_DVSN_CD'], body['ORD_OBJT_CBLC_DVSN_CD']) == ('02', '00', '10')
  assert (body['ORD_QTY'], body['ORD_UNPR'], body['RSVN_ORD_END_DT']) == ('3', '50000', '20270115')
  assert all(isinstance(v, str) for v in body.values())

def test_list_covers_living_reservations_and_converts_numbers():
  calls, get = recorder([ITEM])
  orders = fetch_recent_resv(ACCOUNT, TODAY, get=get)
  _, tr_id, params = calls[0]
  assert tr_id == 'CTSC0004R' and params['RSVN_ORD_ORD_DT'] == '20261115' and params['RSVN_ORD_END_DT'] == '20261223'
  assert orders[0]['ord_rsvn_qty'] == 3 and orders[0]['tot_ccld_qty'] == 0

def test_list_is_empty_when_output_is_missing():
  assert fetch_recent_resv(ACCOUNT, TODAY, get=lambda *a: {'rt_cd': '0'}) == []

def test_cancel_sends_seq_and_order_date():
  calls, post = recorder({'NRML_PRCS_YN': 'Y'})
  assert cancel_resv(ACCOUNT, to_resv(ITEM), post) == {'nrml_prcs_yn': 'Y'}
  path, tr_id, body = calls[0]
  assert path.endswith('/order-resv-rvsecncl') and tr_id == 'CTSC0009U'
  assert body['RSVN_ORD_SEQ'] == '0000088793' and body['RSVN_ORD_ORD_DT'] == '20261217'

def test_cancel_not_processed_is_an_error():
  with pytest.raises(RuntimeError):
    cancel_resv(ACCOUNT, to_resv(ITEM), lambda *a: {'output': {'NRML_PRCS_YN': 'N'}})

def test_find_ignores_leading_zeros():
  orders = [to_resv(ITEM)]
  assert find_resv(orders, '88793') is orders[0] and find_resv(orders, '1') is None

def test_line_shows_key_facts_and_reject_reason():
  line = resv_line(to_resv({**ITEM, 'prcs_rslt': '거부', 'rjct_rson2': '하한가 미만'}))
  assert '88793' in line and '3주 @50,000원' in line and '종료 20270115' in line and '거부 (하한가 미만)' in line

@pytest.mark.parametrize('end, ok', [
  (date(2026, 12, 16), False), (date(2026, 12, 17), True), (date(2027, 1, 15), True), (date(2027, 1, 16), False),
])
def test_end_date_is_within_30_days(end, ok):
  assert (validate_end(end, TODAY) is None) == ok

@pytest.mark.parametrize('when, ok', [
  ((2026, 12, 16, 7, 29), True), ((2026, 12, 16, 7, 30), False), ((2026, 12, 16, 15, 39), False), ((2026, 12, 16, 15, 40), True),
  ((2026, 12, 16, 23, 40), False), ((2026, 12, 17, 0, 9), False), ((2026, 12, 17, 0, 10), True), ((2026, 12, 19, 12, 0), True),
])
def test_resv_hours(when, ok):
  assert is_resv_open(datetime(*when, tzinfo=KST)) == ok

@pytest.mark.parametrize('mode, qty, hour, word', [('off', 1, 16, '꺼져'), ('mock', 1, 16, '모의'), ('live', 10, 16, '상한'), ('live', 1, 10, '15:40')])
def test_refusal_reasons(monkeypatch, mode, qty, hour, word):
  monkeypatch.setattr(order_resv.settings, 'TOTAL_CAPITAL', 1_000_000)
  monkeypatch.setattr(order_resv.settings, 'TRADING_MODE', mode)
  assert word in refusal('005930', qty, 50_000, END, EVENING.replace(hour=hour))

def test_no_refusal_for_valid_live_reservation(monkeypatch):
  monkeypatch.setattr(order_resv.settings, 'TOTAL_CAPITAL', 1_000_000)
  monkeypatch.setattr(order_resv.settings, 'TRADING_MODE', 'live')
  assert refusal('005930', 1, 50_000, END, EVENING) is None
