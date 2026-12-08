# 전송 없이: 가짜 후보와 버튼 변환만 확인한다
from send_candidates import demo_found, demo_messages, to_markup
from telegram_messages import Message, candidate_text

def test_demo_found_is_samsung_below_zone():
  found = demo_found()
  text = candidate_text(found)
  assert '삼성전자 (005930)' in text and '종가 150,000원' in text
  assert '예약 매수가 156,000원' in text and '이미 매수가 아래 (예약가보다 4.0% 낮음)' in text

def test_demo_messages_start_with_notice_and_have_buttons():
  messages = demo_messages()
  assert '가짜 데이터' in messages[0].text
  assert to_markup(messages[0]) is None
  markup = to_markup(messages[-1])
  assert [b.text for row in markup.inline_keyboard for b in row] == ['✅ 주문', '✏️ 가격 바꾸기']

def test_to_markup_none_without_buttons():
  assert to_markup(Message('x', [])) is None
