# 네트워크 · DB 없이: 체결 합계와 판단 (일부 체결도 체결, 다른 계좌 기록 · 마감 전 오늘 주문은 건너뜀, 한 건 실패해도 계속)
from datetime import date

from bot.fill_check import check_fills, due_entries, fill_totals

DAY, TODAY = date(2026, 12, 14), date(2026, 12, 15)

def entry(odno: str, account_type: str = 'paper', ord_dt: date = DAY) -> dict:
  return {'ord_dt': ord_dt, 'odno': odno, 'pdno': '003280', 'account_type': account_type, 'ord_qty': 10, 'ord_unpr': 1_000}

def line(qty: int, amt: int, name: str = '흥아해운') -> dict:
  return {'prdt_name': name, 'tot_ccld_qty': qty, 'tot_ccld_amt': amt}

def test_fill_totals_sums_original_and_cancel_lines():
  assert fill_totals([line(3, 2_940), line(0, 0)]) == {'tot_ccld_qty': 3, 'tot_ccld_amt': 2_940, 'prdt_name': '흥아해운'}
  assert fill_totals([]) == {'tot_ccld_qty': 0, 'tot_ccld_amt': 0, 'prdt_name': ''}

def test_due_entries_keeps_only_current_account_type():
  entries = [entry('1', 'paper'), entry('2', 'live')]
  assert [e['odno'] for e in due_entries(entries, 'paper', TODAY, True)] == ['1']

def test_due_entries_skips_todays_orders_before_close():
  entries = [entry('1', ord_dt=DAY), entry('2', ord_dt=TODAY)]
  assert [e['odno'] for e in due_entries(entries, 'paper', TODAY, include_today=False)] == ['1']
  assert [e['odno'] for e in due_entries(entries, 'paper', TODAY, include_today=True)] == ['1', '2']

def test_check_fills_marks_any_executed_quantity_and_continues_after_failure():
  results = {'1': [line(10, 9_800)], '2': [line(0, 0)], '3': 'boom', '4': [line(4, 4_000), line(0, 0)]}
  def fetch(day, code, odno):
    if results[odno] == 'boom':
      raise RuntimeError('조회 오류')
    return results[odno]
  filled, failed = check_fills([entry('1'), entry('2'), entry('3'), entry('4')], fetch)
  assert [(e['odno'], e['tot_ccld_qty'], e['tot_ccld_amt']) for e in filled] == [('1', 10, 9_800), ('4', 4, 4_000)]   # 일부 체결(4/10)도 체결
  assert [e['odno'] for e, _ in failed] == ['3']
