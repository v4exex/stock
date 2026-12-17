# ✏️ 가격 바꾸기 대화: 단계별 처리 함수를 가짜 업데이트로 확인한다 (텔레그램 · 네트워크 없음)
import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from telegram.ext import ConversationHandler

from bot.place import SAVE_FAILED_TEXT
from bot.price import (CANCEL_TEXT, CONFIRM, DUPLICATE_TEXT, NO_CAPITAL_TEXT, NO_INFO_TEXT, ORDERING_TEXT, WAIT_PRICE,
                       build_price_handlers, make_price_flow, remember_sent)
from rn.candidate import Candidate
from screening.service import Screened
from bot.messages import callback_data

DAY = date(2026, 12, 8)
CHAT = 111
CAPITAL = 18_000_000  # 1차 금액 2,000,000원 (원금의 1/9)

def found() -> dict:
  return {'code': '251270', 'name': '넷마블', 'close': 31250, 'limit_base': 31250,
          'candidate': Candidate(30000, 50000, 31200, Decimal('0.0016'), False)}

class FakeMessage:
  def __init__(self, text=None):
    self.text, self.sent = text, []
  async def reply_text(self, text, reply_markup=None):
    self.sent.append((text, reply_markup))

class FakeQuery:
  def __init__(self, data):
    self.data, self.edits, self.answered = data, [], False
  async def answer(self):
    self.answered = True
  async def edit_message_text(self, text):
    self.edits.append(text)

def make_update(data=None, text=None, chat=CHAT):
  message = FakeMessage(text)
  query = FakeQuery(data) if data else None
  return SimpleNamespace(callback_query=query, effective_chat=SimpleNamespace(id=chat), effective_message=message), message, query

def make_context(known=True):
  bot_data = {'sent': {('251270', DAY): found()}} if known else {}
  return SimpleNamespace(bot_data=bot_data, user_data={})

def run(coro):
  return asyncio.run(coro)

class FakePlace:
  # 주문 함수 대신 호출을 기록하고 정해 둔 결과 글을 돌려준다
  def __init__(self, text='접수됨'):
    self.text, self.calls = text, []
  def __call__(self, found, day, price, qty):
    self.calls.append((found['code'], day, price, qty))
    return self.text

def start_flow(capital=CAPITAL, known=True, chat=CHAT, place=None):
  flow = make_price_flow(CHAT, capital, place or FakePlace())
  update, message, query = make_update(data=callback_data('price', '251270', DAY), chat=chat)
  context = make_context(known)
  return flow, run(flow['start'](update, context)), message, context, query

def test_start_asks_price_with_zone_and_limits():
  _, state, message, context, query = start_flow()
  assert state == WAIT_PRICE and query.answered
  text = message.sent[0][0]
  assert '넷마블' in text and '31,200원' in text and '21,900원 ~ 40,600원' in text and '/cancel' in text
  assert context.user_data['pending']['day'] == DAY

def test_start_without_known_alert_or_capital_or_other_chat_ends():
  assert start_flow(known=False)[1] == ConversationHandler.END and start_flow(known=False)[2].sent[0][0] == NO_INFO_TEXT
  assert start_flow(capital=None)[2].sent[0][0] == NO_CAPITAL_TEXT
  _, state, message, _, _ = start_flow(chat=999)
  assert state == ConversationHandler.END and message.sent == []

def test_bad_price_asks_again_and_valid_price_goes_to_confirm():
  flow, _, _, context, _ = start_flow()
  update, message, _ = make_update(text='삼만')
  assert run(flow['got_price'](update, context)) == WAIT_PRICE and '숫자로' in message.sent[0][0]
  update, message, _ = make_update(text='99999')  # 가격제한폭 밖
  assert run(flow['got_price'](update, context)) == WAIT_PRICE and '21,900원 ~ 40,600원' in message.sent[0][0]
  update, message, _ = make_update(text='31234')
  assert run(flow['got_price'](update, context)) == CONFIRM
  text, markup = message.sent[0]
  assert '31,234원 → 호가 단위로 내림 31,200원' in text and '수량 64주' in text
  assert [b.text for row in markup.inline_keyboard for b in row] == ['✅ 이 가격으로 주문', '↩️ 원래 가격']

def test_less_than_one_share_has_no_confirm_button():
  flow, _, _, context, _ = start_flow(capital=90_000)  # 1차 금액 10,000원 < 1주
  update, message, _ = make_update(text='31200')
  assert run(flow['got_price'](update, context)) == CONFIRM
  _, markup = message.sent[0]
  assert [b.text for row in markup.inline_keyboard for b in row] == ['↩️ 원래 가격']

def test_confirm_orders_at_typed_price_and_reset_returns_to_zone_price():
  place = FakePlace('접수됨')
  flow, _, _, context, _ = start_flow(place=place)
  update, _, _ = make_update(text='31234')   # 호가 내림 31,200원 · 2,000,000원 ÷ 31,200 = 64주
  run(flow['got_price'](update, context))
  update, _, query = make_update(data=callback_data('confirm', '251270', DAY))
  assert run(flow['confirm'](update, context)) == ConversationHandler.END
  assert query.edits == [ORDERING_TEXT, '접수됨'] and place.calls == [('251270', DAY, 31200, 64)]
  flow, _, _, context, _ = start_flow()
  update, _, query = make_update(data=callback_data('reset', '251270', DAY))
  assert run(flow['confirm'](update, context)) == ConversationHandler.END and '31,200원으로 돌아갑니다' in query.edits[0]
  assert 'pending' not in context.user_data

def test_confirm_without_pending_price_does_not_order():
  place = FakePlace()
  flow, _, _, context, _ = start_flow(place=place)   # 가격을 입력하기 전에 확인 버튼이 온 경우
  update, _, query = make_update(data=callback_data('confirm', '251270', DAY))
  run(flow['confirm'](update, context))
  assert query.edits == [NO_INFO_TEXT] and place.calls == []

def test_cancel_clears_pending():
  flow, _, _, context, _ = start_flow()
  update, message, _ = make_update()
  assert run(flow['cancel'](update, context)) == ConversationHandler.END
  assert message.sent[0][0] == CANCEL_TEXT and 'pending' not in context.user_data

def order_click(place, capital=CAPITAL, context=None, known=True, chat=CHAT):
  flow = make_price_flow(CHAT, capital, place)
  context = context or make_context(known)
  update, message, query = make_update(data=callback_data('order', '251270', DAY), chat=chat)
  run(flow['order'](update, context))
  return message, query, context

def test_order_button_orders_at_zone_price_with_first_amount():
  place = FakePlace('접수됨')
  message, query, _ = order_click(place)
  assert query.answered and [t for t, _ in message.sent] == [ORDERING_TEXT, '접수됨']
  assert place.calls == [('251270', DAY, 31200, 64)]   # 예약가 31,200원 · 원금의 1/9 = 2,000,000원

def test_order_button_ignores_unknown_alert_missing_capital_and_other_chat():
  place = FakePlace()
  assert order_click(place, known=False)[0].sent[0][0] == NO_INFO_TEXT
  assert order_click(place, capital=None)[0].sent[0][0] == NO_CAPITAL_TEXT
  assert order_click(place, capital=90_000)[0].sent[0][0].startswith('주문 가능 금액')   # 1주도 못 산다
  assert order_click(place, chat=999)[0].sent == []
  assert place.calls == []

def test_order_button_pressed_twice_orders_once_when_result_unknown():
  place = FakePlace('주문 결과를 확인하지 못했습니다 (시간 초과). 확인 전에 다시 주문하지 마세요.')
  _, _, context = order_click(place)
  message, _, _ = order_click(place, context=context)
  assert message.sent[-1][0] == DUPLICATE_TEXT and len(place.calls) == 1

def test_order_button_can_retry_after_refusal_and_after_accept():
  # 접수 뒤의 중복은 bot/place.py가 보유 · 미체결로 막는다. 여기서는 보내는 중일 때만 막는다
  context = make_context()
  assert order_click(FakePlace('주문하지 않았습니다: 사유'), context=context)[2] is context
  retry = FakePlace('✅ 접수')
  order_click(retry, context=context)
  assert len(retry.calls) == 1
  order_click(retry, context=context)
  assert len(retry.calls) == 2

def test_order_button_stays_blocked_when_result_unknown_or_save_failed():
  for text in ('주문 결과를 확인하지 못했습니다 (시간 초과). 한투 앱에서 확인', f'✅ 접수\n{SAVE_FAILED_TEXT}'):
    context = make_context()
    first = FakePlace(text)
    order_click(first, context=context)
    order_click(first, context=context)
    assert len(first.calls) == 1, text

def test_remember_sent_keys_by_code_and_day():
  bot_data = {}
  remember_sent(bot_data, Screened(DAY, [], [found()]))
  assert bot_data['sent'][('251270', DAY)]['name'] == '넷마블'

def test_build_price_handlers_returns_conversation_and_order_handler():
  handlers = build_price_handlers(CHAT, CAPITAL, FakePlace())
  assert len(handlers) == 2 and isinstance(handlers[0], ConversationHandler)
