# 장중 체결 알림(bot.fill_alert): 첫 목록은 기준값, 그 뒤 늘어난 체결만 알린다. 네트워크 없음
from bot.fill_alert import FillMemory, check_fills, fills_text, new_fills

def order(odno='0005108400', filled=0, amount=0, qty=3, side='현금매수', ord_dt='20261217'):
  return {'ord_dt': ord_dt, 'odno': odno, 'pdno': '180640', 'prdt_name': '한진칼', 'sll_buy_dvsn_cd_name': side,
          'ord_qty': qty, 'tot_ccld_qty': filled, 'tot_ccld_amt': amount}

def test_first_list_is_only_a_baseline():
  memory = FillMemory()
  assert check_fills('실전', [order(filled=3, amount=508_500)], memory) is None
  assert memory.ready and memory.seen == {('20261217', '0005108400'): 3}

def test_alerts_only_the_increase_and_once():
  memory = FillMemory()
  check_fills('실전', [order()], memory)                        # 기준: 미체결
  text = check_fills('실전', [order(filled=1, amount=169_500)], memory)
  assert '💰 [실전] 체결' in text and '한진칼 (180640) 매수 1주 체결' in text and '누적 1/3주' in text and '평균 169,500원' in text
  text = check_fills('실전', [order(filled=3, amount=508_500)], memory)
  assert '매수 2주 체결' in text and '누적 3/3주' in text
  assert check_fills('실전', [order(filled=3, amount=508_500)], memory) is None   # 그대로면 알리지 않는다

def test_new_order_filled_between_checks_and_sell_side():
  memory = FillMemory()
  check_fills('실전', [order(filled=3, amount=508_500)], memory)
  sell = order(odno='0005109000', filled=3, amount=520_000, side='현금매도')
  text = check_fills('실전', [order(filled=3, amount=508_500), sell], memory)
  assert '매도 3주 체결' in text and '주문번호 0005109000' in text and '0005108400' not in text

def test_same_order_number_on_another_day_is_a_different_order():
  assert new_fills([order(filled=2, ord_dt='20261218')], {('20261217', '0005108400'): 3}) == [(order(filled=2, ord_dt='20261218'), 2)]

def test_no_fills_no_text():
  assert fills_text('실전', []) is None
