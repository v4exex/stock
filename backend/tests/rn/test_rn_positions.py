# 한도에 세는 것은 보유 종목뿐이다. 보유가 차면 새 종목의 미체결 매수를 취소 대상으로 고른다 (이미 보유한 종목의 미체결은 남긴다)
from rn.positions import excess_pending_buys, held_codes, is_pending_buy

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

def test_held_codes_counts_holdings_only():
  assert held_codes([{'pdno': '005930'}, {'pdno': '251270'}]) == {'005930', '251270'}
  assert held_codes([]) == set()

HELD3 = [{'pdno': '005930'}, {'pdno': '251270'}, {'pdno': '000660'}]

def test_no_cancel_while_holdings_are_below_the_limit():
  assert excess_pending_buys(HELD3[:2], [order(pdno='035720')]) == []

def test_full_holdings_cancel_pending_buys_of_new_codes_only():
  new, held_again = order(pdno='035720', odno='1'), order(pdno='005930', odno='2')   # 이미 보유한 종목의 미체결(2차 매수 등)은 남긴다
  done, sell, cancelled = order(pdno='035720', rmn_qty=0, tot_ccld_qty=10), order(pdno='111111', sll_buy_dvsn_cd_name='현금매도'), order(pdno='222222', cncl_yn='Y')
  assert excess_pending_buys(HELD3, [new, held_again, done, sell, cancelled]) == [new]
