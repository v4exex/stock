# 차트의 내 포지션: 조회 구간 나누기 · 체결 줄 정리 · 기법 꼬리표 · 1차 기록 요약 (DB · 한투 없음)
from datetime import date

from rn.chart_position import entry_view, position_view, query_periods, tag_execution

ENTRY = {'ord_dt': date(2026, 10, 1), 'odno': '0000123', 'rn_lower': 75000, 'rn_upper': 100000, 'zone_price': 78000, 'hold_days': 60,
         'tot_ccld_qty': 10, 'tot_ccld_amt': 780000, 'filled_dt': date(2026, 10, 1)}
SECOND = {'ord_dt': date(2026, 10, 1), 'odno': '0000123', 'drop_pct': 20, 'ord_rsvn_qty': 20, 'ord_rsvn_unpr': 62400,
          'rsvn_end_dt': date(2026, 10, 31), 'rsvn_ord_rcit_dt': date(2026, 10, 1), 'tot_ccld_qty': None, 'cncl_ord_dt': None}

def order(day, odno, side, qty, amount, unpr, tmd='100000'):
  return {'ord_dt': day, 'odno': odno, 'sll_buy_dvsn_cd': side, 'tot_ccld_qty': qty, 'tot_ccld_amt': amount, 'ord_unpr': unpr, 'ord_tmd': tmd}

def test_query_periods_split_at_three_months():
  today = date(2026, 12, 18)
  assert query_periods(date(2026, 11, 1), today) == [(date(2026, 11, 1), today, False)]
  old = query_periods(date(2026, 6, 1), today)
  assert old[0] == (date(2026, 6, 1), date(2026, 9, 19), True) and old[1] == (date(2026, 9, 20), today, False)

def test_tags_bot_first_buy_inferred_second_and_sell():
  rows = position_view([ENTRY], [SECOND], [
    order('20261001', '0000123', '02', 10, 780000, 78000),
    order('20261015', '0000200', '02', 20, 1248000, 62400),
    order('20261020', '0000300', '01', 10, 900000, 90000),
    order('20260901', '0000050', '01', 5, 400000, 80000),   # 1차 체결 전 매도 → 모름
    order('20261021', '0000400', '02', 0, 0, 70000),         # 체결 0 → 뺀다
  ])['executions']
  assert [(r['ord_dt'].isoformat(), r['label'], r['how']) for r in rows] == [
    ('2026-09-01', '매도', None), ('2026-10-01', '1차', 'bot'), ('2026-10-15', '2차', 'inferred'), ('2026-10-20', '매도', 'inferred')]
  assert rows[1]['avg_price'] == 78000 and rows[1]['side'] == 'buy' and rows[3]['side'] == 'sell'

def test_buy_outside_reservation_is_unknown():
  row = {'ord_dt': date(2026, 11, 5), 'odno': '9', 'side': 'buy', 'ord_unpr': 62400}
  assert tag_execution(row, [ENTRY], [SECOND]) == {'strategy': None, 'how': None, 'label': '매수'}

def test_entry_view_has_expiry_take_profits_and_seconds():
  view = entry_view(ENTRY, [SECOND, {**SECOND, 'odno': 'other'}])
  assert view['avg_price'] == 78000 and view['expiry_dt'] == date(2026, 11, 30)
  assert [t['pct'] for t in view['take_profits']] == [7.0, 13.5, 20.0] and view['take_profits'][0]['price'] == 83500
  assert view['seconds'] == [{'drop_pct': 20, 'price': 62400, 'qty': 20, 'end_dt': date(2026, 10, 31), 'cancelled': False, 'filled_qty': 0}]

def test_unfilled_entry_has_no_avg_or_lines():
  view = entry_view({**ENTRY, 'tot_ccld_qty': None, 'tot_ccld_amt': None, 'filled_dt': None}, [])
  assert view['avg_price'] is None and view['expiry_dt'] is None and view['take_profits'] == []
