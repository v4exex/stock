# 체결 꼬리표 · 마커 글자 · 1차 기록 요약 (공통 이름 체결 줄, DB · 한투 없음)
from datetime import date

from rn.chart_position import entry_view, marker_label, position_view, tag_all, tag_execution

ENTRY = {'ord_dt': date(2026, 10, 1), 'odno': '0000123', 'pdno': '005930', 'rn_lower': 75000, 'rn_upper': 100000, 'zone_price': 78000,
         'hold_days': 60, 'tot_ccld_qty': 10, 'tot_ccld_amt': 780000, 'filled_dt': date(2026, 10, 1)}
SECOND = {'ord_dt': date(2026, 10, 1), 'odno': '0000123', 'pdno': '005930', 'drop_pct': 20, 'ord_rsvn_qty': 20, 'ord_rsvn_unpr': 62400,
          'rsvn_end_dt': date(2026, 10, 31), 'rsvn_ord_rcit_dt': date(2026, 10, 1), 'tot_ccld_qty': None, 'cncl_ord_dt': None}

def execution(day, order_id, side, qty, amount, price, code='005930', tmd='100000'):
  return {'broker': 'kis', 'account': 'live', 'ord_dt': day, 'order_id': order_id, 'ord_tmd': tmd, 'stck_shrn_iscd': code, 'name': '삼성전자',
          'side': side, 'order_price': price, 'qty': qty, 'amount': amount}

def test_tags_bot_first_buy_inferred_second_and_sell():
  rows = tag_all([
    execution(date(2026, 10, 1), '0000123', 'buy', 10, 780000, 78000),
    execution(date(2026, 10, 15), '0000200', 'buy', 20, 1248000, 62400),
    execution(date(2026, 10, 20), '0000300', 'sell', 10, 900000, 90000),
    execution(date(2026, 9, 1), '0000050', 'sell', 5, 400000, 80000),               # 1차 체결 전 매도 → 모름
    execution(date(2026, 10, 20), '0000301', 'sell', 3, 300000, 100000, code='000660'),   # 기록 없는 종목 → 모름
  ], [ENTRY], [SECOND])
  assert [(r['strategy'], r['how']) for r in rows] == [('rn', 'bot'), ('rn', 'inferred'), ('rn', 'inferred'), (None, None), (None, None)]

def test_buy_outside_reservation_is_unknown():
  row = execution(date(2026, 11, 5), '9', 'buy', 1, 62400, 62400)
  assert tag_execution(row, [ENTRY], [SECOND]) == {'strategy': None, 'how': None}

def test_marker_labels():
  assert marker_label({'side': 'buy', 'strategy': 'rn', 'how': 'bot'}) == '1차'
  assert marker_label({'side': 'buy', 'strategy': 'rn', 'how': 'inferred'}) == '2차'
  assert marker_label({'side': 'sell', 'strategy': None, 'how': None}) == '매도'
  assert marker_label({'side': 'buy', 'strategy': None, 'how': None}) == '매수'

def test_entry_view_has_expiry_take_profits_and_seconds():
  view = entry_view(ENTRY, [SECOND, {**SECOND, 'odno': 'other'}])
  assert view['avg_price'] == 78000 and view['expiry_dt'] == date(2026, 11, 30)
  assert [t['pct'] for t in view['take_profits']] == [7.0, 13.5, 20.0] and view['take_profits'][0]['price'] == 83500
  assert view['seconds'] == [{'drop_pct': 20, 'price': 62400, 'qty': 20, 'end_dt': date(2026, 10, 31), 'cancelled': False, 'filled_qty': 0}]

def test_unfilled_entry_has_no_avg_or_lines():
  view = entry_view({**ENTRY, 'tot_ccld_qty': None, 'tot_ccld_amt': None, 'filled_dt': None}, [])
  assert view['avg_price'] is None and view['expiry_dt'] is None and view['take_profits'] == []

def test_position_view_formats_executions():
  row = {**execution(date(2026, 10, 1), '0000123', 'buy', 10, 780000, 78000), 'strategy': 'rn', 'how': 'bot'}
  view = position_view([ENTRY], [SECOND], [row])
  assert view['executions'][0]['label'] == '1차' and view['executions'][0]['avg_price'] == 78000 and len(view['entries']) == 1
