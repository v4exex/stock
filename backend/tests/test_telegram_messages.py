# 후보 메시지 만들기: 글자 · 버튼 · 콜백 데이터 (텔레그램 · 네트워크 없음)
from datetime import date
from decimal import Decimal

import pytest

from rn_candidate import Candidate
from telegram_messages import (DISCLAIMER, build_messages, callback_data, candidate_buttons, candidate_text,
                               format_market_cap, parse_callback)

DAY = date(2026, 12, 7)

def found(code='251270', below=False, distance='0.0016') -> dict:
  c = Candidate(30000, 50000, 31200, Decimal(distance), below)
  return {'code': code, 'name': '넷마블', 'close': 31250, 'market_cap': 25419, 'big_volume_days': 1,
          'days_since_touch': 215, 'candidate': c}

def test_callback_round_trip_and_length_limit():
  data = callback_data('order', '251270', DAY)
  assert parse_callback(data) == ('order', '251270', DAY)
  assert len(data.encode()) <= 64

@pytest.mark.parametrize('bad', ['buy:251270:2026-12-07', 'order:251270', 'order:251270:날짜'])
def test_parse_callback_rejects_bad_data(bad):
  with pytest.raises(ValueError):
    parse_callback(bad)

def test_market_cap_units():
  assert format_market_cap(25419) == '2.5조'
  assert format_market_cap(3716) == '3,716억'

def test_candidate_text_has_required_fields_and_disclaimer():
  text = candidate_text(found())
  for part in ('넷마블 (251270)', '종가 31,250원', '2.5조', 'RN선 30,000원 (상단 50,000원)', '예약 매수가 31,200원',
               '0.2% 하락 필요', '215일 전', '1,500억 거래대금 1회', DISCLAIMER):
    assert part in text

def test_below_candidate_is_marked():
  text = candidate_text(found(below=True, distance='-0.009'))
  assert '이미 매수가 아래 (예약가보다 0.9% 낮음)' in text

def test_live_uses_current_price_label():
  assert '현재가 31,250원' in candidate_text(found(), live=True)

def test_buttons_hide_order_when_full():
  full = candidate_buttons('251270', DAY, can_order=False)
  assert [b.text for row in full for b in row] == ['✏️ 가격 바꾸기']
  open_ = candidate_buttons('251270', DAY)
  assert [b.text for row in open_ for b in row] == ['✅ 주문', '✏️ 가격 바꾸기']

def test_build_messages_header_then_one_per_candidate():
  messages = build_messages([found('A'), found('B')], DAY)
  assert len(messages) == 3 and '후보 2개' in messages[0].text and messages[0].buttons == []
  assert messages[1].buttons[0][0].data == callback_data('order', 'A', DAY)

def test_build_messages_empty_and_live_header():
  assert '후보가 없습니다' in build_messages([], DAY)[0].text
  assert '확정 아님' in build_messages([], DAY, live=True)[0].text
