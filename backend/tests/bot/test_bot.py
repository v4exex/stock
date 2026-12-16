# 봇 흐름: 장중 결과 → 메시지, 동시 조회 막기, 본인 chat_id만 반응 (텔레그램 · 네트워크 없음)
import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from bot.app import BUSY_TEXT, NOW_BUTTON, WAIT_TEXT, build_app, keyboard, make_now_handler
from bot.candidate_alert import FULL_TEXT, NO_DATA_TEXT, live_messages, room_for_new
from rn.candidate import Candidate
from screening.service import Screened

DAY = date(2026, 12, 8)

def found() -> dict:
  return {'code': '005930', 'name': '삼성전자', 'close': 150000, 'market_cap': 10844846, 'big_volume_days': 243,
          'days_since_touch': 12, 'candidate': Candidate(150000, 200000, 156000, Decimal('-0.04'), True)}

def test_keyboard_is_persistent_with_now_button():
  kb = keyboard()
  assert kb.keyboard[0][0].text == NOW_BUTTON and kb.is_persistent

def test_live_messages_for_no_data_and_results():
  assert [m.text for m in live_messages(None)] == [NO_DATA_TEXT]
  messages = live_messages(Screened(DAY, [], [found()], fetched=283, failed=2))
  assert len(messages) == 2 and '확정 아님' in messages[0].text and '받지 못한 종목 2개' in messages[0].text

class FakeMessage:
  def __init__(self): self.sent = []
  async def reply_text(self, text, reply_markup=None): self.sent.append(text)

def run_handler(compute, bot_data=None, count_held=lambda: set()):
  message = FakeMessage()
  update = SimpleNamespace(effective_message=message)
  context = SimpleNamespace(bot_data={} if bot_data is None else bot_data)
  asyncio.run(make_now_handler(compute, count_held=count_held)(update, context))
  return message.sent, context.bot_data

def test_now_handler_sends_wait_then_results_and_releases_lock():
  sent, bot_data = run_handler(lambda: Screened(DAY, [], [found()]))
  assert sent[0] == WAIT_TEXT and '삼성전자 (005930)' in sent[2]
  assert bot_data['busy'] is False

def buttons(messages):
  return [b.text for m in messages for row in m.buttons for b in row]

def test_live_messages_drop_order_button_and_say_why_when_full():
  result = Screened(DAY, [], [found()])
  assert '✅ 주문' in buttons(live_messages(result)) and FULL_TEXT not in live_messages(result)[0].text
  full = live_messages(result, can_order=False)
  assert '✅ 주문' not in buttons(full) and '✏️ 가격 바꾸기' in buttons(full) and FULL_TEXT in full[0].text

def test_room_for_new_counts_held_codes_and_keeps_button_when_lookup_fails():
  assert room_for_new(lambda: {'111111', '222222'}) is True
  assert room_for_new(lambda: {'111111', '222222', '333333'}) is False
  def broken(): raise RuntimeError('한투 오류')
  assert room_for_new(broken) is True   # 누르는 순간 주문 쪽에서 다시 확인한다

def test_now_handler_hides_order_button_when_three_positions_are_open():
  full = {'111111', '222222', '333333'}
  sent, _ = run_handler(lambda: Screened(DAY, [], [found()]), count_held=lambda: full)
  assert FULL_TEXT in sent[1]

def test_now_handler_refuses_while_busy():
  called = []
  sent, _ = run_handler(lambda: called.append(1), bot_data={'busy': True})
  assert sent == [BUSY_TEXT] and called == []

def test_now_handler_reports_error_and_releases_lock():
  def boom(): raise RuntimeError('x')
  message = FakeMessage()
  context = SimpleNamespace(bot_data={})
  try:
    asyncio.run(make_now_handler(boom)(SimpleNamespace(effective_message=message), context))
  except RuntimeError:
    pass
  assert '오류' in message.sent[-1] and context.bot_data['busy'] is False

def test_build_app_registers_command_button_and_price_handlers_restricted_to_chat():
  app = build_app('123456789:' + 'A' * 35, 111)
  handlers = app.handlers[0]
  assert len(handlers) == 5  # /start · /now · 하단 버튼 · ✏️ 가격 대화 · ✅ 주문 안내
  # 명령 · 하단 버튼은 필터로 본인 chat_id만 받고, 콜백 버튼 쪽(✏️ · ✅)은 핸들러 안에서 chat_id를 확인한다 (test_bot_price.py)
  assert all('Chat' in repr(h.filters) for h in handlers[:3])
