# 체결 알림 글. 태그(계획 금액 대비 ±10% 밖)는 2차 알림에 붙일 것이라 여기서는 계산만 확인하고, 1차 체결 알림에는 붙지 않는다
from bot.fill_text import deviation_tag, fill_text, failure_text

def entry(qty: int, amt: int) -> dict:
  return {'ord_dt': '2026-12-15', 'odno': '0000023895', 'pdno': '003280', 'prdt_name': '흥아해운', 'ord_qty': 100, 'ord_unpr': 1_000,
          'tot_ccld_qty': qty, 'tot_ccld_amt': amt}   # 계획 금액 100,000원

def test_no_tag_within_ten_percent_both_ways():
  assert deviation_tag(entry(100, 91_000)) == '' and deviation_tag(entry(100, 109_000)) == '' and deviation_tag(entry(100, 100_000)) == ''

def test_tag_appears_outside_ten_percent():
  assert deviation_tag(entry(30, 30_000)) == ' ⚠️ 계획 대비 -70%'
  assert deviation_tag(entry(100, 125_000)) == ' ⚠️ 계획 대비 +25%'

def test_fill_text_shows_quantity_average_price_and_order():
  text = fill_text('모의투자', entry(100, 98_000))
  assert text.startswith('✅ [모의투자] 1차 체결\n') and '100주 @980원 (금액 98,000원)' in text and '주문 100주 @1,000원' in text and '⚠️' not in text

def test_first_fill_alert_has_no_tag_even_when_far_from_plan():
  assert fill_text('모의투자', entry(30, 30_000)).split('\n')[0] == '✅ [모의투자] 1차 체결'

def test_failure_text_lists_entries():
  text = failure_text('모의투자', [({'pdno': '003280', 'odno': '1'}, RuntimeError('500'))])
  assert '확인하지 못했습니다' in text and '003280' in text and '500' in text
