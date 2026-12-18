# 한투 체결 수집: 날짜 나누기 · 3개월 이전 구분 · 한투 줄 → 공통 이름 (DB · 한투 없음)
from datetime import date

from collect.executions import fetch_rows, is_before, parse_since, to_row, weekdays

KIS_ORDER = {'ord_dt': '20261211', 'odno': '0000123', 'pdno': '005930', 'prdt_name': '삼성전자', 'sll_buy_dvsn_cd': '02',
             'ord_tmd': '101500', 'ord_unpr': 70000, 'tot_ccld_qty': 10, 'tot_ccld_amt': 700000}

def test_to_row_uses_common_names():
  assert to_row(KIS_ORDER, 'live') == {
    'broker': 'kis', 'account': 'live', 'ord_dt': date(2026, 12, 11), 'order_id': '0000123', 'ord_tmd': '101500', 'stck_shrn_iscd': '005930',
    'name': '삼성전자', 'side': 'buy', 'order_price': 70000, 'qty': 10, 'amount': 700000}
  assert to_row({**KIS_ORDER, 'sll_buy_dvsn_cd': '01'}, 'paper')['side'] == 'sell'

def test_weekdays_and_three_month_boundary():
  assert weekdays(date(2026, 12, 18), date(2026, 12, 21)) == [date(2026, 12, 18), date(2026, 12, 21)]   # 금 · 월
  today = date(2026, 12, 18)
  assert is_before(date(2026, 9, 19), today) and not is_before(date(2026, 9, 20), today)

def test_fetch_rows_keeps_filled_only_and_marks_old_days():
  asked = []
  def fetch_day(day, before):
    asked.append((day, before))
    return [KIS_ORDER, {**KIS_ORDER, 'odno': '9', 'tot_ccld_qty': 0}]
  rows = fetch_rows(fetch_day, [date(2026, 6, 1), date(2026, 12, 11)], date(2026, 12, 18), 'live', sleep=lambda s: None)
  assert asked == [(date(2026, 6, 1), True), (date(2026, 12, 11), False)]
  assert [r['order_id'] for r in rows] == ['0000123', '0000123']

def test_since_defaults_to_catch_up_days():
  today = date(2026, 12, 18)
  assert parse_since([], today) == date(2026, 12, 11)
  assert parse_since(['--since', '2025-03-01'], today) == date(2025, 3, 1)
