# 버튼 주문 순서(bot/place.first_order): 검사 → 주문 → 기록 → 안내 글. KIS · DB 없이 가짜로 확인한다
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from bot.place import SAVE_FAILED_TEXT, first_order
from rn.candidate import Candidate

DAY = date(2026, 12, 14)
CAPITAL = 18_000_000   # 1차 2,000,000원 · 1회 상한(2차) 4,000,000원
FOUND = {'code': '251270', 'name': '넷마블', 'candidate': Candidate(30000, 50000, 31200, Decimal('0.0016'), False)}
KIS = SimpleNamespace(label='모의투자', account_no='12345678-01', post=lambda *a: {})

class Calls:
  def __init__(self, place_error=None, save_error=None, placed=(), held_codes=(), open_error=None, pending_codes=(), pending_error=None):
    self.place_error, self.save_error, self.placed = place_error, save_error, set(placed)
    self.held_codes, self.open_error = set(held_codes), open_error
    self.pending_codes, self.pending_error = set(pending_codes), pending_error
    self.placed_calls, self.saved = [], []
  def has_pending(self, code):
    if self.pending_error:
      raise self.pending_error
    return code in self.pending_codes
  def count_held(self):
    if self.open_error:
      raise self.open_error
    return self.held_codes
  def place(self, account, code, qty, price, post):
    self.placed_calls.append((account.cano, code, qty, price))
    if self.place_error:
      raise self.place_error
    return {'odno': '0000123', 'krx_fwdg_ord_orgno': '91252', 'ord_tmd': '101500'}
  def save(self, row):
    if self.save_error:
      raise self.save_error
    self.saved.append(row)

def order(calls, *, price=31200, qty=64, mode='mock', capital=CAPITAL, as_of=DAY, kis=KIS):
  return first_order(FOUND, as_of, price, qty, mode=mode, capital=capital, today=DAY, kis=kis,
                     load_placed=lambda: calls.placed, save=calls.save, count_held=calls.count_held,
                     has_pending=calls.has_pending, place=calls.place)

def test_three_open_positions_refuse_a_new_order():
  calls = Calls(held_codes={'111111', '222222', '333333'})
  text = order(calls)
  assert text.startswith('주문하지 않았습니다') and '이미 3종목' in text and calls.placed_calls == [] and calls.saved == []

def test_two_open_positions_still_allow_an_order():
  calls = Calls(held_codes={'111111', '222222'})
  assert '접수되었습니다' in order(calls)

def test_unknown_open_positions_refuse_instead_of_guessing():
  calls = Calls(open_error=RuntimeError('한투 오류'))
  text = order(calls)
  assert text.startswith('주문하지 않았습니다') and '확인하지 못했습니다' in text and calls.placed_calls == []

def test_accepted_order_is_saved_with_original_zone_price_and_60_days():
  calls = Calls()
  text = order(calls, price=31200)
  assert '✅ [모의투자] 1차 주문이 접수되었습니다' in text and '64주 @ 31,200원' in text and '주문번호 0000123' in text
  assert calls.placed_calls == [('12345678', '251270', 64, 31200)]
  row = calls.saved[0]
  assert (row['odno'], row['pdno'], row['account_type'], row['hold_days'], row['zone_price'], row['ord_unpr']) == ('0000123', '251270', 'paper', 60, 31200, 31200)

def test_changed_price_keeps_zone_price_of_the_alert():
  calls = Calls()
  order(calls, price=30000, qty=66)
  assert calls.saved[0]['zone_price'] == 31200 and calls.saved[0]['ord_unpr'] == 30000

def test_guard_refusals_do_not_order():
  for kwargs, word in [({'mode': 'off'}, '꺼져'), ({'capital': None}, '원금'), ({'qty': 200}, '상한'), ({'price': 31234}, '호가 단위'),
                       ({'as_of': date(2026, 12, 1)}, '너무 달라')]:
    calls = Calls()
    text = order(calls, **kwargs)
    assert text.startswith('주문하지 않았습니다') and word in text, (kwargs, text)
    assert calls.placed_calls == [] and calls.saved == []

def test_already_placed_alert_is_refused_while_the_stock_is_held():
  calls = Calls(placed={('251270', DAY, 'first')}, held_codes={'251270'})
  assert '이미 1차 주문을 냈습니다' in order(calls) and calls.placed_calls == []

PLACED = {('251270', DAY, 'first')}

def test_same_alert_can_order_again_when_not_held_and_nothing_pending():
  # 같은 알림으로 샀다가 전량 매도했거나 주문이 취소된 경우
  calls = Calls(placed=PLACED)
  assert '접수되었습니다' in order(calls) and len(calls.placed_calls) == 1

def test_same_alert_stays_blocked_while_held_or_pending_or_unknown():
  for kwargs in ({'held_codes': {'251270'}}, {'pending_codes': {'251270'}}, {'open_error': RuntimeError('한투 오류')},
                 {'pending_error': RuntimeError('한투 오류')}):
    calls = Calls(placed=PLACED, **kwargs)
    text = order(calls)
    assert calls.placed_calls == [], (kwargs, text)
    assert '이미 1차 주문을 냈습니다' in text or text.startswith('주문하지 않았습니다'), (kwargs, text)

def test_pending_order_of_another_stock_does_not_block():
  calls = Calls(placed=PLACED, pending_codes={'111111'}, held_codes={'222222'})
  assert '접수되었습니다' in order(calls)

def test_bad_account_number_is_refused_in_korean():
  calls = Calls()
  text = order(calls, kis=SimpleNamespace(label='모의투자', account_no=None, post=None))
  assert text.startswith('주문하지 않았습니다') and 'KIS_ACCOUNT_NO' in text and calls.placed_calls == []

def test_kis_rejection_is_not_saved():
  calls = Calls(place_error=RuntimeError('잔고 부족'))
  text = order(calls)
  assert text == '주문이 거절되었습니다: 잔고 부족' and calls.saved == []

def test_unknown_failure_warns_not_to_reorder_and_is_not_saved():
  calls = Calls(place_error=TimeoutError('시간 초과'))
  text = order(calls)
  assert '확인하지 못했습니다' in text and '다시 주문하지 마세요' in text and calls.saved == []

def test_save_failure_still_reports_the_accepted_order():
  calls = Calls(save_error=RuntimeError('DB 끊김'))
  text = order(calls)
  assert '접수되었습니다' in text and SAVE_FAILED_TEXT in text
