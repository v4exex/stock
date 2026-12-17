# 네트워크 · DB 없이: 2차 예약 행 만들기, 저장 → 전송 순서, 거절 · 응답 없음 처리
from datetime import date, datetime

import pytest

from bot.second_order import Io, is_ready, reserve_all, second_rows
from kis.market_hours import KST

TODAY = date(2026, 12, 16)
ENTRY = {'ord_dt': TODAY, 'odno': '0000123', 'pdno': '005930', 'zone_price': 10_400, 'hold_days': 60, 'filled_dt': TODAY, 'tot_ccld_qty': 4, 'tot_ccld_amt': 41_600}
NAMES = {'005930': '삼성전자'}   # 2차 총 10주 → 3 · 4 · 3

def fake_io(log: list, **changes) -> Io:
  def place(code, qty, price, end):
    log.append(('place', price, qty, end))
    return f'seq{price}'
  base = Io(refuse=lambda *a: None, save=lambda row: log.append(('save', row['ord_rsvn_unpr'])), place=place,
            mark=lambda row, seq: log.append(('mark', seq)), remove=lambda row: log.append(('remove', row['ord_rsvn_unpr'])))
  return base._replace(**changes)

def run(log, entries=(ENTRY,), reserved=frozenset(), names=NAMES, **changes):
  return reserve_all('실전', list(entries), set(reserved), names, TODAY, fake_io(log, **changes))

def failing(error):
  def call(*args):
    raise error
  return call

def test_rows_are_three_prices_until_30_days_after_fill():
  rows = second_rows(ENTRY, set(), TODAY)
  assert [(r['drop_pct'], r['ord_rsvn_unpr'], r['ord_rsvn_qty']) for r in rows] == [(17, 8_630, 3), (20, 8_320, 4), (23, 8_000, 3)]
  assert {r['rsvn_end_dt'] for r in rows} == {date(2027, 1, 15)}

def test_prices_follow_actual_fill_price_not_zone_price():
  # 예약가 10,400이 아니라 12,000원에 3주 체결: 2차는 12,000 기준 (총 7주, 남는 1주는 -20% 건 → 2 · 3 · 2)
  rows = second_rows({**ENTRY, 'tot_ccld_qty': 3, 'tot_ccld_amt': 36_000}, set(), TODAY)
  assert [(r['drop_pct'], r['ord_rsvn_unpr'], r['ord_rsvn_qty']) for r in rows] == [(17, 9_960, 2), (20, 9_600, 3), (23, 9_240, 2)]

def test_only_latest_entry_of_a_stock_gets_second_orders():
  # 같은 종목을 팔고 다시 산 경우: 이전 기록(0000122)은 건너뛰고 나중 기록(0000123)에만 건다
  older = {**ENTRY, 'odno': '0000122', 'filled_dt': date(2026, 12, 15), 'ord_dt': date(2026, 12, 15)}
  log = []
  run(log, entries=(older, ENTRY))
  assert [item[0] for item in log].count('place') == 3
  assert {item[1] for item in log if item[0] == 'save'} == {8_630, 8_320, 8_000}

def test_end_date_counts_from_fill_day_and_expired_entry_has_no_rows():
  assert second_rows({**ENTRY, 'filled_dt': date(2026, 12, 14)}, set(), TODAY)[0]['rsvn_end_dt'] == date(2027, 1, 13)
  assert second_rows({**ENTRY, 'filled_dt': date(2026, 11, 16)}, set(), TODAY) == []

def test_saves_before_sending_each_order():
  log = []
  text = run(log)[0]
  assert [step[0] for step in log] == ['save', 'place', 'mark'] * 3
  assert '삼성전자' in text and text.count('✅') == 3

def test_already_reserved_prices_are_not_sent_again():
  log = []
  run(log, reserved={(TODAY, '0000123', 17), (TODAY, '0000123', 20)})
  assert [step[1] for step in log if step[0] == 'place'] == [8_000]
  assert run([], reserved={(TODAY, '0000123', p) for p in (17, 20, 23)}) == []

def test_sold_out_stock_gets_no_reservation():
  log = []
  assert run(log, names={}) == [] and log == []

def test_clear_rejection_removes_record_so_it_can_retry():
  log = []
  text = run(log, place=failing(RuntimeError('KIS 오류 X: 거절')))[0]
  assert [step[0] for step in log] == ['save', 'remove'] * 3 and text.count('❌') == 3

def test_unknown_result_keeps_record_and_asks_to_check():
  log = []
  text = run(log, place=failing(TimeoutError('시간 초과')))[0]
  assert [step[0] for step in log] == ['save'] * 3 and '한투 앱에서 확인' in text

def test_nothing_is_sent_when_record_cannot_be_saved():
  log = []
  text = run(log, save=failing(OSError('DB 끊김')))[0]
  assert log == [] and text.count('⛔') == 3

def test_safety_refusal_stops_before_saving():
  log = []
  text = run(log, refuse=lambda *a: '1회 상한 초과')[0]
  assert log == [] and '1회 상한 초과' in text

def test_seq_is_shown_when_marking_fails():
  text = run([], mark=failing(OSError('DB 끊김')))[0]
  assert 'seq8630' in text and '저장에 실패' in text

@pytest.mark.parametrize('hour, minute, ok', [(10, 0, False), (15, 45, False), (16, 0, True), (23, 45, False), (7, 0, True)])
def test_ready_after_batch_time(hour, minute, ok):
  assert is_ready(datetime(2026, 12, 16, hour, minute, tzinfo=KST)) == ok
