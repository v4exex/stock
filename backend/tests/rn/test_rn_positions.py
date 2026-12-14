# 한도에 세는 종목: 보유 + 미체결 매수 (취소 · 체결 완료 · 매도 주문은 세지 않는다)
from rn.positions import is_pending_buy, open_codes

def order(**kwargs) -> dict:
  return {'pdno': '251270', 'sll_buy_dvsn_cd_name': '현금매수', 'cncl_yn': '', 'ord_qty': 10, 'tot_ccld_qty': 0, 'rmn_qty': 10, **kwargs}

def test_pending_buy_is_unfilled_or_partly_filled_buy_with_remaining_quantity():
  assert is_pending_buy(order())
  assert is_pending_buy(order(tot_ccld_qty=4, rmn_qty=6))

def test_filled_cancelled_and_sell_orders_are_not_pending():
  assert not is_pending_buy(order(tot_ccld_qty=10, rmn_qty=0))
  assert not is_pending_buy(order(tot_ccld_qty=0, rmn_qty=0))                 # 한투는 취소돼도 cncl_yn을 비워 보낸다
  assert not is_pending_buy(order(cncl_yn='Y'))
  assert not is_pending_buy(order(sll_buy_dvsn_cd_name='현금매도'))
  assert not is_pending_buy(order(sll_buy_dvsn_cd_name='매수취소'))

def test_open_codes_unions_holdings_and_pending_buys_without_double_counting():
  holdings = [{'pdno': '005930'}, {'pdno': '251270'}]
  orders = [order(pdno='251270'), order(pdno='000660'), order(pdno='035720', rmn_qty=0, tot_ccld_qty=10)]
  assert open_codes(holdings, orders) == {'005930', '251270', '000660'}
  assert open_codes([], []) == set()
