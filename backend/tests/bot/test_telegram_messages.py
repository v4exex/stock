# 후보 메시지 만들기: 글자 · 버튼 · 콜백 데이터 (텔레그램 · 네트워크 없음)
from datetime import date
from decimal import Decimal

import pytest

from rn.candidate import Candidate
from bot.messages import (DISCLAIMER, build_messages, callback_data, candidate_buttons, candidate_text,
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

def test_candidate_text_has_required_fields_without_disclaimer():
  text = candidate_text(found())
  for part in ('넷마블 (251270)', '종가 31,250원', '2.5조', 'RN선 30,000원 (상단 50,000원)', '예약 매수가 31,200원',
               '0.2% 하락 필요', '215일 전', '1,500억 거래대금 1회'):
    assert part in text
  assert DISCLAIMER not in text

def test_envelope_line_only_when_near():
  text = candidate_text({**found(), 'env_lower': 30_000, 'env_near': True})
  assert '📉 엔벨로프(20,20) 하단 근접: 하단 30,000원 · 예약가와 +4.0%' in text
  assert '엔벨로프' not in candidate_text({**found(), 'env_lower': 20_000, 'env_near': False})
  assert '엔벨로프' not in candidate_text(found())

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

def test_price_change_text_shows_floor_gap_quantity_and_second_price_note():
  from rn.order_plan import plan_order
  from bot.messages import price_change_text
  plan = plan_order(31_200, 1_000_000)
  text = price_change_text(31_200, 31_200, Decimal(31234), plan)
  for part in ('입력 가격 31,234원 → 호가 단위로 내림 31,200원', '원래 예약가 31,200원 대비 +0.0%', '수량 32주 · 금액 998,400원',
               '2차 매수가는 1차 실제 체결가 기준입니다.'):
    assert part in text

def test_price_change_text_for_skip_and_reduced_cases():
  from rn.order_plan import plan_order
  from bot.messages import price_change_text
  skipped = price_change_text(31_200, 2_000_000, None, plan_order(2_000_000, 1_000_000))
  assert '주문 가격 2,000,000원' in skipped and '⚠️' in skipped and '수량' not in skipped
  reduced = price_change_text(31_200, 31_200, None, plan_order(31_200, 1_000_000, cash=500_000))
  assert '목표 금액보다 줄였습니다' in reduced

def test_confirm_buttons_and_callbacks():
  from bot.messages import confirm_buttons
  assert [b.text for r in confirm_buttons('005930', DAY) for b in r] == ['✅ 이 가격으로 주문', '↩️ 원래 가격']
  assert [b.text for r in confirm_buttons('005930', DAY, can_confirm=False) for b in r] == ['↩️ 원래 가격']
  assert parse_callback(confirm_buttons('005930', DAY)[0][0].data)[0] == 'confirm'

# ── 최근 악재 공시 경고 ──

def test_candidate_text_shows_bad_news_warning_and_caps_lines():
  from datetime import date as _d
  from screening.bad_news import BadNews
  from bot.messages import bad_news_lines
  items = [BadNews(_d(2024, 3, 8 - i), '유상증자', f'유상증자결정 {i}') for i in range(5)]
  lines = bad_news_lines({'bad_news': items})
  assert lines[0] == '⚠️ 최근 악재 공시 5건' and len(lines) == 5 and lines[-1] == '· 외 2건'
  assert lines[1] == '· 03-08 [유상증자] 유상증자결정 0'

def test_no_warning_lines_without_bad_news():
  from bot.messages import bad_news_lines
  assert bad_news_lines({}) == [] and bad_news_lines({'bad_news': []}) == []

# ── 1차 예상 금액 ──

def test_first_order_line_shows_amount_and_shares_when_capital_given():
  from bot.messages import first_order_lines
  f = found('A')   # 예약가 기준: 원금 1,800만 원이면 1차 200만 원
  zone = f['candidate'].zone_price
  line = first_order_lines(f, 18_000_000)[0]
  assert line == f'1차 예상 {2_000_000 // zone * zone:,}원 · {2_000_000 // zone:,}주 (예약가 기준)'
  assert '1차 예상' in candidate_text(f, capital=18_000_000) and '1차 예상' not in candidate_text(f)

def test_first_order_line_hidden_without_capital_and_explains_when_under_one_share():
  from bot.messages import first_order_lines
  assert first_order_lines(found('A'), None) == []
  assert '1주 가격' in first_order_lines(found('A'), 18_000)[0]   # 1차 2,000원 < 1주

def test_flow_lines_mark_both_buy_and_show_amounts():
  from bot.messages import flow_lines
  lines = flow_lines({'flow5': (1234, -200), 'both10': True})
  assert lines[0].startswith('🔥 양매수') and '외국인 +12.3억' in lines[1] and '기관 -2.0억' in lines[1]

def test_flow_lines_without_both_or_data():
  from bot.messages import flow_lines
  assert len(flow_lines({'flow5': (100, 100), 'both10': False})) == 1
  assert flow_lines({'flow5': None}) == ['수급: 데이터 없음'] and flow_lines({}) == []

def test_header_mentions_excluded_by_flow_filter():
  assert '수급 필터로 3개 제외' in build_messages([], DAY, excluded=3)[0].text
